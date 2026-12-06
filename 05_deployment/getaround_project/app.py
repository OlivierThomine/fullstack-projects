import streamlit as st
import pandas as pd
import plotly.express as px 

DATA_URL = ("data/get_around_delay_analysis.xlsx")

####### CONFIG
st.set_page_config(
    page_title="Get Around",
    page_icon="🚗",
    layout="wide"
  )

####### TITLE AND TEXT
st.title('🚗 Getaround Rental Delay Analysis', text_alignment='center')
st.markdown("""
This dashboard analyzes rental delays and their impact on subsequent bookings.

It aims to evaluate whether introducing a minimum buffer time between rentals
can reduce conflicts while limiting the impact on booking volume.
""")

@st.cache_data
def load_data():
    data = pd.read_excel(DATA_URL)
    return data

data = load_data()

####### CREATE NECESSARY DATAFRAMES
df = data.copy()

df['was_late'] = (
    (df['delay_at_checkout_in_minutes'] > 0) & 
    (df['state'] == 'ended')
    )

df['rental_started_with_delay'] = (
    (df['state'] == 'ended') &
    (df['previous_ended_rental_id'].notna()) &
    (df['delay_at_checkout_in_minutes'] > df['time_delta_with_previous_rental_in_minutes'])
)

df_ended = df[df['state'] == 'ended']
df_at_risk = df_ended[df_ended['previous_ended_rental_id'].notna()]
overlap_cases = df_at_risk[df_at_risk['rental_started_with_delay'] == True]

# Filter extreme delay values to focus on typical behavior.
# Using mean + 1 std (instead of 3 std) to keep a stricter and more representative range for analysis.
df_outliers_filtered = df_ended[(df_ended['delay_at_checkout_in_minutes'] > 0)
                                    & (df_ended['delay_at_checkout_in_minutes'] < 
                                        (df_ended['delay_at_checkout_in_minutes'].mean()
                                        + 1 * df_ended['delay_at_checkout_in_minutes'].std()))]


####### KEY METRICS
with st.container(border=True):
    st.header('Key metrics')
    st.markdown('All metrics are computed on completed rentals. At-risk rentals are bookings that directly follow a previous completed rental and may be impacted by delays.')
    col1, col2, col3, col4 = st.columns(4)
    late_rate = df_ended['was_late'].mean()
    overlap_rate = df_ended['rental_started_with_delay'].mean()
    at_risk_rental_per = df_ended['previous_ended_rental_id'].notna().mean()
    overlap_rate_at_risk = df_at_risk['rental_started_with_delay'].mean()

    with col1:
        st.metric(
            label='Late return rate', 
            value=f'{late_rate * 100:.2f}%',
            border=True
        )

    with col2:  
        st.metric(
            label='At-risk rentals (%)', 
            value=f'{at_risk_rental_per * 100:.2f}%',
            border=True
        )

    with col3:
        st.metric(
            label='Overlap rate among at-risk rentals',
            value=f'{overlap_rate_at_risk * 100:.2f}%',
            border=True
        )

    with col4:
        st.metric(
            label='Overlap rate among all completed rentals', 
            value=f'{overlap_rate * 100:.2f}%',
            border=True
        )
        
        
    st.markdown("""
        **Key insight:**  
        Late returns are very common, but real conflicts remain rare.  
        Only a small subset of rentals, called at-risk rentals, is exposed to overlap risk, and within this group, conflicts occur significantly more often.  
        This shows that operational issues are concentrated in at-risk rentals rather than across all bookings.
    """)

    fig_distribution = px.histogram(
        data_frame=df_outliers_filtered, 
        x="delay_at_checkout_in_minutes",
        title="Delay at checkout distribution",
        nbins=50,
        labels={
            "delay_at_checkout_in_minutes": "Delay at checkout (min)",
        }
    )

    st.plotly_chart(fig_distribution)
    st.markdown("""
            Note: This chart focuses on positive checkout delays and extreme values are excluded for readability.
            It is meant to highlight typical delay patterns rather than exceptional cases.
            """)
    st.markdown("""
    **Insight:**  
    Most delays are short, meaning that relatively small buffer times can already reduce a large share of potential conflicts.
    """)

####### THRESHOLD
with st.container(border=True):
    st.header('Threshold Simulation')

    st.subheader('Interactive threshold simulation')
    st.write('Use the slider to simulate the impact of introducing a minimum buffer time between two rentals.')
    threshold_slider = st.slider("Buffer time (minutes)", 
                        min_value=0, 
                        max_value=120, 
                        step=30,
                        value=60)

    thresholds = [0, 30, 60, 90, 120]
    threshold_results = []

    for threshold in thresholds:
        affected_ratio = (
            df_at_risk['time_delta_with_previous_rental_in_minutes'] < threshold
        ).sum() / df_at_risk.shape[0]
        resolved_ratio = (
            overlap_cases['time_delta_with_previous_rental_in_minutes'] < threshold
        ).sum() / overlap_cases.shape[0]

        threshold_metrics = {
            "Threshold": threshold, 
            "At-risk rentals affected": round(affected_ratio * 100, 2),
            "Overlap cases solved": round(resolved_ratio * 100, 2)
        }
        threshold_results.append(threshold_metrics)
    
    df_threshold = pd.DataFrame(data=threshold_results)

    fig_threshold = px.line(
        data_frame=df_threshold,
        x="Threshold",
        y=["At-risk rentals affected", "Overlap cases solved"],
        title="Trade-off between booking impact and conflict resolution",
        color_discrete_map={
            "Overlap cases solved":"#E74C3C",
            "At-risk rentals affected": "#1f77b4"
        },
        labels={
            'value': "Percentage (%)"
        }
    )
    fig_threshold.add_vline(x=threshold_slider, line_dash="dash", line_color="green", annotation_text=f"Threshold: {threshold_slider} min", annotation_position="top right")
    st.plotly_chart(fig_threshold)
    st.markdown("""
                **How to read this chart:**  
                - The line 'At-risk rentals affected' represents the share of bookings that would be impacted by the buffer.  
                - The line 'Overlap cases solved' represents the share of conflicts that would be prevented.  

                As the threshold increases, more conflicts are solved, but more bookings are also affected.
                """)

    affected_ratio = (
        (df_at_risk['time_delta_with_previous_rental_in_minutes'] < threshold_slider).mean())
    affected_count = (
    (df_at_risk['time_delta_with_previous_rental_in_minutes'] < threshold_slider).sum())


    resolved_ratio = (
            (overlap_cases['time_delta_with_previous_rental_in_minutes'] < threshold_slider).mean())
    resolved_count = (
            (overlap_cases['time_delta_with_previous_rental_in_minutes'] < threshold_slider).sum())

    col5, col6, col7, col8 = st.columns(4)

    with col5:
        st.metric(
            label='At-risk rentals affected (%)',
            value=f'{affected_ratio * 100:.2f}%',
            border=True
        )

    with col6:
        st.metric(
            label='At-risk rentals affected (count)',
            value=affected_count,
            border=True
        )

    with col7:
        st.metric(
            label='Overlap cases solved (%)',
            value=f'{resolved_ratio * 100:.2f}%',
            border=True
        )
    
    with col8:
        st.metric(
            label='Overlap cases solved (count)',
            value=resolved_count,
            border=True
        )

    if threshold_slider == 0:
        st.markdown("""
        **Interpretation:**  
        No buffer is applied. This represents the current situation, with no restrictions between at-risk rentals.
        """)
    elif threshold_slider <= 30:
        st.markdown("""
        **Interpretation:**  
        This is a conservative buffer. It limits the impact on bookings while already resolving a significant share of conflicts.
        """)
    elif threshold_slider <= 60:
        st.markdown("""
        **Interpretation:**  
        This represents a balanced trade-off between reducing conflicts and preserving booking volume.
        """)
    else:
        st.markdown("""
        **Interpretation:**  
        This is a more aggressive buffer. It maximizes conflict resolution but may significantly impact booking availability.
        """)

    st.caption("Percentages are calculated on at-risk rentals only (consecutive completed bookings).")


####### SCOPE
with st.container(border=True):
    st.header("Scope Analysis: Mobile vs Connect")
    st.write("This section compares booking volume, late return frequency, and overlap risk across check-in types.")

    df_scope = (
    df_ended
    .groupby("checkin_type")
    .agg(
        late_return=("was_late", "mean"),
        overlap_rate=("rental_started_with_delay", "mean"),
        count=("checkin_type", "size")
    )
    .reset_index()
    )

    df_scope["share"] = df_scope["count"] / df_scope["count"].sum()

    df_scope["share"] = (df_scope["share"] * 100).round(2)
    df_scope["late_return"] = (df_scope["late_return"] * 100).round(2)
    df_scope["overlap_rate"] = (df_scope["overlap_rate"] * 100).round(2)

    df_scope = df_scope[["checkin_type", "share", "late_return", "overlap_rate"]]
    df_scope.columns = [
        "Check-in type",
        "Share of completed rentals (%)",
        "Late return rate (%)",
        "Overlap rate (%)"
    ]

    st.dataframe(df_scope)

    st.markdown("""
    **Interpretation:**  
    Mobile rentals represent the majority of completed bookings and show the highest late return rate.  
    Connect rentals, although less frequent, have a higher overlap rate, meaning they are more sensitive to timing issues.

    **Product implication:**  
    The buffer should ideally apply to both check-in types.  
    If prioritization is needed, Connect cars could be targeted first due to their higher conflict risk.
    """)

    fig_scope = px.bar(
        df_scope, 
        x='Check-in type', 
        y='Overlap rate (%)', 
        title='Actual overlap risk by check-in type',
        text=df_scope['Overlap rate (%)']
        )
    
    st.plotly_chart(fig_scope)
    st.caption("The chart focuses on overlap risk, which is the most critical metric.")

####### CONCLUSION
st.header("Conclusion")

st.markdown("""
**Key takeaways:**

- Late returns are very frequent, affecting more than half of completed rentals.
- However, real conflicts remain limited at a global level, impacting only a small share of bookings.
- The risk is highly concentrated within at-risk rentals (consecutive bookings), where nearly 1 out of 6 leads to an overlap.

**Product recommendation:**

- A 60-minute buffer provides the best balance between reducing conflicts and preserving booking volume.
- A 90-minute buffer can be considered if the priority is to maximize reliability and minimize customer friction.
- The feature should ideally be applied to both check-in types, with a possible priority on Connect cars, which are more sensitive to timing issues.

Overall, most conflicts occur within short time gaps, meaning that relatively small buffers can significantly improve the user experience without heavily impacting the business.
""")

####### DATA
with st.expander("Preview raw data"):
    st.dataframe(data.head(100))
    st.write(f"Dataset Shape: {data.shape[0]} rows x {data.shape[1]} columns")
