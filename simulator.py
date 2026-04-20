import streamlit as st
import random
import pandas as pd
from collections import deque


# ==========================================
# MODULE 1: SIMULATION ENGINE
# ==========================================
def simulate_memory(ref_string, num_frames, algorithm):
    memory = []
    faults = 0
    hits = 0
    history = []  # To store memory state at each step for visualization

    # For LRU tracking
    lru_queue = []

    for page in ref_string:
        is_fault = False

        if page in memory:
            hits += 1
            if algorithm == "LRU":
                lru_queue.remove(page)
                lru_queue.append(page)
        else:
            is_fault = True
            faults += 1
            if len(memory) < num_frames:
                memory.append(page)
                if algorithm == "LRU":
                    lru_queue.append(page)
            else:
                if algorithm == "FIFO":
                    memory.pop(0)
                    memory.append(page)
                elif algorithm == "LRU":
                    lru_page = lru_queue.pop(0)
                    idx = memory.index(lru_page)
                    memory[idx] = page
                    lru_queue.append(page)

        # Save state for dashboard
        state = {
            "Incoming Page": page,
            "Memory State": list(memory),  # Copy current state
            "Status": "Hit" if not is_fault else "Fault"
        }
        history.append(state)

    return faults, hits, history


# ==========================================
# MODULE 2: WORKLOAD GENERATOR
# ==========================================
def generate_workload(workload_type, length, max_page_id):
    if workload_type == "Random":
        return [random.randint(0, max_page_id) for _ in range(length)]
    elif workload_type == "Localized (Looping)":
        # Simulates a program stuck in a loop accessing the same few pages
        base = [random.randint(0, max_page_id) for _ in range(3)]
        return [random.choice(base) if random.random() < 0.8 else random.randint(0, max_page_id) for _ in range(length)]


# ==========================================
# MODULE 3: VISUALIZATION DASHBOARD
# ==========================================
st.set_page_config(page_title="OS Virtual Memory Simulator", layout="wide")

# --- HIDE STREAMLIT DEPLOY BUTTON & MENU ---
hide_st_style = """
            <style>
            #MainMenu {visibility: hidden;}
            header {visibility: hidden;}
            .stDeployButton {display:none;}
            </style>
            """
st.markdown(hide_st_style, unsafe_allow_html=True)

st.title("🖥️ Virtual Memory Simulator")
st.markdown("Observe demand paging, page faults, and replacement algorithms in action.")

# --- Sidebar Controls ---
st.sidebar.header("Simulation Parameters")
num_frames = st.sidebar.slider("RAM Size (Number of Frames)", min_value=2, max_value=10, value=3)
max_pages = st.sidebar.slider("Total Unique Pages in System", min_value=5, max_value=20, value=10)
ref_len = st.sidebar.slider("Length of Reference String", min_value=10, max_value=50, value=20)

algorithm = st.sidebar.selectbox("Page Replacement Algorithm", ["FIFO", "LRU"])
workload = st.sidebar.selectbox("Workload Type", ["Random", "Localized (Looping)"])

if st.sidebar.button("Run Simulation"):
    # Generate workload
    reference_string = generate_workload(workload, ref_len, max_pages)

    st.subheader(f"Generated Memory Reference String ({workload})")
    st.write(reference_string)

    # Run simulation
    faults, hits, history = simulate_memory(reference_string, num_frames, algorithm)

    # --- Metrics Dashboard ---
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Memory Requests", ref_len)
    col2.metric("Page Faults", faults)
    col3.metric("Hit Ratio", f"{(hits / ref_len) * 100:.1f}%")

    st.divider()

    # --- Step-by-Step Visualization ---
    st.subheader("Memory Allocation Process")

    # Convert history to a structured format for a table
    display_data = []
    for step, item in enumerate(history):
        row = {
            "Step": step + 1,
            "Requested Page": item["Incoming Page"],
            "Status": item["Status"]
        }
        # Pad memory frames so the table looks clean
        for i in range(num_frames):
            if i < len(item["Memory State"]):
                row[f"Frame {i + 1}"] = item["Memory State"][i]
            else:
                row[f"Frame {i + 1}"] = "-"
        display_data.append(row)

    df = pd.DataFrame(display_data)


    # Highlight faults in red and hits in green
    def color_status(val):
        color = '#ff4b4b' if val == 'Fault' else '#00cc66' if val == 'Hit' else ''
        return f'color: {color}'


    st.dataframe(df.style.map(color_status, subset=['Status']), use_container_width=True)

    # --- Performance Chart ---
    st.subheader("Performance Graph (Cumulative Faults Over Time)")

    # Calculate cumulative faults for the chart
    cumulative_faults = []
    curr_faults = 0
    for item in history:
        if item["Status"] == "Fault":
            curr_faults += 1
        cumulative_faults.append(curr_faults)

    chart_data = pd.DataFrame({
        "Memory Requests": range(1, ref_len + 1),
        "Cumulative Page Faults": cumulative_faults
    })

    st.line_chart(chart_data, x="Memory Requests", y="Cumulative Page Faults")