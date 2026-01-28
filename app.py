import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

# Reward point valuations (cents per point/mile)
REWARD_VALUATIONS = {
    "Cash Back": 1.0,
    "Chase Ultimate Rewards": 1.5,
    "Amex Membership Rewards": 1.2,
    "Capital One Miles": 1.0,
    "Citi ThankYou Points": 1.0,
    "Bank of America Points": 1.0,
    "Wells Fargo Points": 1.0,
    "Marriott Bonvoy": 0.8,
    "Hilton Honors": 0.5,
    "Delta SkyMiles": 1.1,
    "United MileagePlus": 1.2,
    "American Airlines AAdvantage": 1.1,
    "Southwest Rapid Rewards": 1.4,
    "World of Hyatt": 1.7,
    "IHG One Rewards": 0.5,
}

SPENDING_CATEGORIES = [
    "Dining",
    "Travel booked through card provider"
    "Other travel",
    "Groceries", 
    "Gas",
    "Streaming",
    "Online Shopping",
    "Other",
]

st.set_page_config(page_title="Credit Card Comparison Tool", page_icon="💳", layout="wide")
st.title("💳 Credit Card Comparison Tool")
st.markdown("Compare credit card rewards and find the best card for your spending habits.")

# Initialize session state for cards
if "cards" not in st.session_state:
    st.session_state.cards = []

# Sidebar for spending input
st.sidebar.header("Your Average Monthly Spending")
st.sidebar.markdown("Enter your average monthly spending by category:")

monthly_spending = {}
for category in SPENDING_CATEGORIES:
    monthly_spending[category] = st.sidebar.number_input(
        f"{category} ($)", min_value=0, max_value=50000, value=0, step=50, key=f"spend_{category}"
    )

total_monthly = sum(monthly_spending.values())
st.sidebar.markdown(f"**Total Average Monthly Spending: ${total_monthly:,.2f}**")
st.sidebar.markdown(f"**Total Annual Spending: ${total_monthly * 12:,.2f}**")

# Main area - Card input
st.header("➕ Add Credit Cards to Compare")

with st.expander("Add a New Card", expanded=len(st.session_state.cards) == 0):
    col1, col2 = st.columns(2)
    
    with col1:
        card_name = st.text_input("Card Name", placeholder="e.g., Chase Sapphire Preferred")
        annual_fee = st.number_input("Annual Fee ($)", min_value=0, max_value=1000, value=0, step=25)
        reward_type = st.selectbox("Reward Type", options=list(REWARD_VALUATIONS.keys()))
        
        st.markdown(f"*Point valuation: {REWARD_VALUATIONS[reward_type]}¢ per point*")
    
    with col2:
        st.markdown("**Intro Offer**")
        intro_bonus = st.number_input("Intro Bonus (points/miles/$)", min_value=0, max_value=500000, value=0, step=1000)
        intro_spend_req = st.number_input("Minimum Spend Required ($)", min_value=0, max_value=20000, value=0, step=500)
        intro_time_months = st.number_input("Time Period (months)", min_value=1, max_value=24, value=3)
    
    st.markdown("**Rewards Rates by Category (%)**")
    rewards_rates = {}
    rate_cols = st.columns(4)
    for i, category in enumerate(SPENDING_CATEGORIES):
        with rate_cols[i % 4]:
            rewards_rates[category] = st.number_input(
                f"{category}", min_value=0.0, max_value=10.0, value=1.0, step=0.5, key=f"rate_{category}"
            )
    
    if st.button("Add Card", type="primary"):
        if card_name:
            can_meet_intro = (total_monthly * intro_time_months) >= intro_spend_req if intro_spend_req > 0 else True
            card = {
                "name": card_name,
                "annual_fee": annual_fee,
                "reward_type": reward_type,
                "reward_valuation": REWARD_VALUATIONS[reward_type],
                "intro_bonus": intro_bonus,
                "intro_spend_req": intro_spend_req,
                "intro_time_months": intro_time_months,
                "can_meet_intro": can_meet_intro,
                "rewards_rates": rewards_rates.copy(),
            }
            st.session_state.cards.append(card)
            st.success(f"Added {card_name}!")
            st.rerun()
        else:
            st.error("Please enter a card name.")

# Display current cards
if st.session_state.cards:
    st.header("📋 Your Cards")
    
    for i, card in enumerate(st.session_state.cards):
        with st.expander(f"**{card['name']}** - ${card['annual_fee']}/yr | {card['reward_type']}"):
            col1, col2, col3 = st.columns([2, 2, 1])
            with col1:
                st.markdown(f"**Annual Fee:** ${card['annual_fee']}")
                st.markdown(f"**Reward Type:** {card['reward_type']} ({card['reward_valuation']}¢/pt)")
            with col2:
                if card['intro_bonus'] > 0:
                    intro_value = card['intro_bonus'] * card['reward_valuation'] / 100
                    st.markdown(f"**Intro Bonus:** {card['intro_bonus']:,} pts (${intro_value:,.2f})")
                    st.markdown(f"**Requirement:** ${card['intro_spend_req']:,} in {card['intro_time_months']} months")
                    if card['can_meet_intro']:
                        st.success("✅ You can meet this!")
                    else:
                        st.warning("⚠️ May be hard to meet")
            with col3:
                if st.button("🗑️ Remove", key=f"remove_{i}"):
                    st.session_state.cards.pop(i)
                    st.rerun()
            
            st.markdown("**Reward Rates:**")
            rates_df = pd.DataFrame([card['rewards_rates']])
            st.dataframe(rates_df, hide_index=True)
    
    if st.button("Clear All Cards"):
        st.session_state.cards = []
        st.rerun()

# Analysis section
if st.session_state.cards and total_monthly > 0:
    st.header("📈 Analysis")
    
    def calculate_annual_value(card, spending, include_intro=True):
        # Calculate rewards earned
        annual_rewards = 0
        for category, spend in spending.items():
            rate = card['rewards_rates'].get(category, 1.0)
            points_earned = spend * 12 * (rate / 100)
            annual_rewards += points_earned
        
        # Convert to dollars
        rewards_value = annual_rewards * card['reward_valuation'] / 100
        
        # Add intro bonus (first year only)
        intro_value = 0
        if include_intro and card['can_meet_intro']:
            intro_value = card['intro_bonus'] * card['reward_valuation'] / 100
        
        # Subtract annual fee
        net_value = rewards_value + intro_value - card['annual_fee']
        
        return {
            'rewards_value': rewards_value,
            'intro_value': intro_value,
            'annual_fee': card['annual_fee'],
            'net_value': net_value,
            'net_value_no_intro': rewards_value - card['annual_fee']
        }
    
    # Calculate values for all cards
    results = []
    for card in st.session_state.cards:
        values = calculate_annual_value(card, monthly_spending)
        results.append({
            'Card': card['name'],
            'Annual Rewards': values['rewards_value'],
            'Intro Bonus Value': values['intro_value'],
            'Annual Fee': values['annual_fee'],
            'Year 1 Net Value': values['net_value'],
            'Ongoing Net Value': values['net_value_no_intro']
        })
    
    results_df = pd.DataFrame(results)
    results_df = results_df.sort_values('Year 1 Net Value', ascending=False)
    
    # Summary table
    st.subheader("💰 Value Summary")
    st.dataframe(
        results_df.style.format({
            'Annual Rewards': '${:,.2f}',
            'Intro Bonus Value': '${:,.2f}',
            'Annual Fee': '${:,.2f}',
            'Year 1 Net Value': '${:,.2f}',
            'Ongoing Net Value': '${:,.2f}'
        }),
        hide_index=True,
        use_container_width=True
    )
    
    # Best card callout
    best_year1 = results_df.iloc[0]
    best_ongoing = results_df.sort_values('Ongoing Net Value', ascending=False).iloc[0]
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("🏆 Best for Year 1", best_year1['Card'], f"${best_year1['Year 1 Net Value']:,.2f}")
    with col2:
        st.metric("🔄 Best Ongoing", best_ongoing['Card'], f"${best_ongoing['Ongoing Net Value']:,.2f}/yr")
    
    # Comparison chart
    st.subheader("📊 Visual Comparison")
    
    fig = go.Figure()
    
    for _, row in results_df.iterrows():
        fig.add_trace(go.Bar(
            name=row['Card'],
            x=['Year 1 Value', 'Ongoing Annual Value'],
            y=[row['Year 1 Net Value'], row['Ongoing Net Value']],
            text=[f"${row['Year 1 Net Value']:,.0f}", f"${row['Ongoing Net Value']:,.0f}"],
            textposition='outside'
        ))
    
    fig.update_layout(
        barmode='group',
        title='Net Annual Value by Card',
        yaxis_title='Value ($)',
        height=400
    )
    st.plotly_chart(fig, use_container_width=True)
    
    # Multi-year projection
    st.subheader("📅 Multi-Year Projection")
    years = list(range(1, 6))
    projection_data = []
    
    for card in st.session_state.cards:
        values = calculate_annual_value(card, monthly_spending)
        cumulative = 0
        for year in years:
            if year == 1:
                cumulative += values['net_value']
            else:
                cumulative += values['net_value_no_intro']
            projection_data.append({
                'Year': year,
                'Card': card['name'],
                'Cumulative Value': cumulative
            })
    
    proj_df = pd.DataFrame(projection_data)
    fig_proj = px.line(proj_df, x='Year', y='Cumulative Value', color='Card',
                       title='Cumulative Value Over Time',
                       markers=True)
    fig_proj.update_layout(height=400, yaxis_title='Cumulative Value ($)')
    st.plotly_chart(fig_proj, use_container_width=True)
    
    # What-if analysis
    st.subheader("🔮 What-If Analysis")
    st.markdown("See how changes in your spending affect card values.")
    
    spend_variation = st.slider("Spending Variation Range (%)", min_value=10, max_value=100, value=25, step=5)
    
    variations = np.linspace(1 - spend_variation/100, 1 + spend_variation/100, 11)
    whatif_data = []
    
    for multiplier in variations:
        adjusted_spending = {k: v * multiplier for k, v in monthly_spending.items()}
        for card in st.session_state.cards:
            values = calculate_annual_value(card, adjusted_spending, include_intro=False)
            whatif_data.append({
                'Spending Level': f"{multiplier*100:.0f}%",
                'Spending Multiplier': multiplier,
                'Card': card['name'],
                'Net Value': values['net_value_no_intro']
            })
    
    whatif_df = pd.DataFrame(whatif_data)
    
    fig_whatif = px.line(whatif_df, x='Spending Multiplier', y='Net Value', color='Card',
                         title=f'Ongoing Value at Different Spending Levels (±{spend_variation}%)',
                         markers=True)
    fig_whatif.update_layout(
        height=400,
        xaxis_title='Spending Level (% of current)',
        yaxis_title='Annual Net Value ($)',
        xaxis_tickformat='.0%'
    )
    st.plotly_chart(fig_whatif, use_container_width=True)
    
    # Breakeven analysis
    st.subheader("⚖️ Breakeven Analysis")
    breakeven_data = []
    for card in st.session_state.cards:
        if card['annual_fee'] > 0:
            # Calculate effective rewards rate
            total_rewards = 0
            total_spend = sum(monthly_spending.values()) * 12
            for category, spend in monthly_spending.items():
                rate = card['rewards_rates'].get(category, 1.0)
                total_rewards += spend * 12 * (rate / 100)
            
            if total_spend > 0:
                avg_rate = (total_rewards / total_spend) * 100
                rewards_per_dollar = avg_rate * card['reward_valuation'] / 10000
                breakeven_annual = card['annual_fee'] / rewards_per_dollar if rewards_per_dollar > 0 else float('inf')
                breakeven_monthly = breakeven_annual / 12
                
                breakeven_data.append({
                    'Card': card['name'],
                    'Annual Fee': card['annual_fee'],
                    'Avg Rewards Rate': f"{avg_rate:.2f}%",
                    'Breakeven Annual Spend': f"${breakeven_annual:,.0f}",
                    'Breakeven Monthly Spend': f"${breakeven_monthly:,.0f}"
                })
    
    if breakeven_data:
        st.dataframe(pd.DataFrame(breakeven_data), hide_index=True, use_container_width=True)
    else:
        st.info("Add cards with annual fees to see breakeven analysis.")

elif not st.session_state.cards:
    st.info("👆 Add some credit cards above to start comparing!")
elif total_monthly == 0:
    st.info("👈 Enter your monthly spending in the sidebar to see analysis.")

# Footer
st.markdown("---")
st.markdown("""
<small>
<b>Notes:</b><br>
• Point valuations are estimates based on typical redemption values<br>
• Actual value may vary based on how you redeem rewards<br>
• This tool does not account for all card benefits (lounges, insurance, etc.)
</small>
""", unsafe_allow_html=True)