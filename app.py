# app.py
import streamlit as st
from datetime import datetime, time
import pandas as pd
from scheduler_agent import SchedulingAgent
from astar_visualizer import (
    generate_time_slots, generate_html_grid, generate_legend_html,
    create_step_summary, get_search_statistics, format_cost_display,
    generate_sequence_dot, AStarVisualizationState
)

st.set_page_config(page_title="AI Club Event Scheduler", page_icon="📅", layout="wide")

# Initialize agent and session state
if 'agent' not in st.session_state:
    st.session_state.agent = SchedulingAgent()
    st.session_state.history = []

agent = st.session_state.agent

# Header & sidebar
st.title("🎓 AI-Driven Club Activity Scheduler")
with st.sidebar:
    st.header("System Status")
    metrics = agent.get_performance_report()
    st.metric("Total Requests", metrics['total_requests_processed'])
    st.metric("Success Rate", metrics['success_rate'])
    st.metric("Scheduled Events", metrics['current_scheduled_events'])
    st.metric("Conflicts Detected", metrics['conflicts_detected'])
    st.markdown("---")
    st.header("AI Components")
    st.markdown("- Knowledge Base\n- Inference Engine\n- A* Search\n- Live Visualization")

tab1, tab2, tab3, tab4, tab5 = st.tabs(["📝 New Event Request","📅 View Schedule","📈 Analytics","🎨 A* Visualization Demo","🔧 System Info"])

with tab1:
    st.header("Submit New Event Request")
    col1, col2 = st.columns(2)
    with col1:
        clubs = list(agent.kb.clubs.keys())
        selected_club = st.selectbox("Club/Organization", clubs, format_func=lambda x: agent.kb.clubs[x]['name'])
        title = st.text_input("Event Title", placeholder="Enter event title")
        event_date = st.date_input("Event Date", value=datetime.now().date())
        st_time = st.time_input("Start Time", value=time(10,0))
        end_time = st.time_input("End Time", value=time(12,0))
        expected_attendance = st.number_input("Expected Attendance", min_value=1, max_value=500, value=50)
    with col2:
        venues = list(agent.kb.venues.keys())
        selected_venue = st.selectbox("Preferred Venue", venues, format_func=lambda x: f"{agent.kb.venues[x]['name']} (Cap: {agent.kb.venues[x]['capacity']})")
        layout = st.selectbox("Seating Layout", options=agent.kb.venues[selected_venue]['supported_layouts'])
        resources = list(agent.kb.resources.keys())
        selected_resources = st.multiselect("Required Resources", resources, format_func=lambda x: agent.kb.resources[x]['name'])
        priority = st.select_slider("Event Priority", [1,2,3], value=1, format_func=lambda x: {1:"Regular",2:"Inter-College",3:"Official"}[x])

    enable_visualization = st.checkbox("Enable A* Search Visualization (if conflicts occur)", value=True)

    if st.button("Submit Request"):
        if not title:
            st.error("Please provide an event title")
        elif st_time >= end_time:
            st.error("End time must be after start time")
        else:
            event_request = {
                'id': f"REQ_{datetime.now().timestamp()}",
                'club': selected_club,
                'title': title,
                'start': datetime.combine(event_date, st_time),
                'end': datetime.combine(event_date, end_time),
                'venue': selected_venue,
                'expected_attendance': expected_attendance,
                'layout': layout,
                'resources': selected_resources,
                'priority': priority
            }
            with st.spinner("AI processing..."):
                response = agent.process_request(event_request, visualize=enable_visualization)
            st.session_state.history.append({'timestamp': response.get('timestamp'), 'request': event_request, 'response': response})
            if response['decision'] == 'APPROVE':
                st.success(response['message'])
                st.write("Confirmed:", response['original_request'])
            else:
                st.error(response['message'])
                st.write("Conflicts:")
                for c in response.get('conflicts', []):
                    st.write("-", c)
                if response.get('visualization_data'):
                    st.markdown("---")
                    st.subheader("A* Search Visualization")
                    viz = response['visualization_data']
                    stats = get_search_statistics(viz)
                    c1, c2, c3, c4 = st.columns(4)
                    c1.metric("Total Steps", stats['total_steps'])
                    c2.metric("Nodes Explored", stats['nodes_explored'])
                    c3.metric("Conflicts Found", stats['conflicts_found'])
                    c4.metric("Solution Cost", stats['solution_cost'])
                    st.markdown(generate_legend_html(), unsafe_allow_html=True)
                    if "llm_summary" in response:st.markdown("### 🧠 LLM Conflict Summary")
                    st.info(response["llm_summary"])
                
                    # grid
                    time_slots = generate_time_slots(9,17,30)
                    venues_list = list(agent.kb.venues.keys())
                    viz_state = AStarVisualizationState()
                    viz_state.all_nodes = viz.get('all_nodes', {})
                    grid_html = generate_html_grid(venues_list, time_slots, viz_state, show_costs=True)
                    st.markdown(grid_html, unsafe_allow_html=True)
                    with st.expander("Detailed Steps"):
                        for step in viz['steps']:
                            st.markdown(f"**Step {step['step_number']}** — {step['message']}")
                    # Sequence diagram (Graphviz)
                    try:
                        dot_src = generate_sequence_dot(viz_state, highlight_node=viz.get('final_solution'))
                        st.graphviz_chart(dot_src)
                    except Exception as e:
                        st.info("Graphviz sequence diagram not available: " + str(e))

with tab2:
    st.header("Current Schedule")
    events = agent.get_schedule_view()
    if events:
        df = pd.DataFrame([{
            'Date': e['start'].strftime('%Y-%m-%d'),
            'Time': f"{e['start'].strftime('%H:%M')}-{e['end'].strftime('%H:%M')}",
            'Event': e.get('title',''),
            'Club': agent.kb.clubs[e['club']]['name'],
            'Venue': agent.kb.venues[e['venue']]['name'],
        } for e in events])
        st.dataframe(df)
    else:
        st.info("No scheduled events yet.")

with tab3:
    st.header("Analytics")
    if agent.kb.events:
        venue_counts = {}
        for e in agent.kb.events:
            venue_counts[e['venue']] = venue_counts.get(e['venue'],0) + 1
        df = pd.DataFrame([{'Venue': agent.kb.venues[k]['name'], 'Events': v} for k,v in venue_counts.items()])
        st.bar_chart(df.set_index('Venue'))
    else:
        st.info("No events to analyze.")

with tab4:
    st.header("A* Demo / How it works")
    st.markdown("To see the live visualization, submit a conflicting request from the 'New Event Request' tab with visualization enabled.")
    st.markdown(generate_legend_html(), unsafe_allow_html=True)

with tab5:
    st.header("System Info")
    st.write("Venues:", len(agent.kb.venues))
    st.write("Clubs:", len(agent.kb.clubs))
    st.write("Rules:", agent.kb.rules)
    st.write("Events stored:", len(agent.kb.events))
