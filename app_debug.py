import streamlit as st

st.title("Debug Test")

# Test 1: Basic input
test_input = st.text_input("Can you type here?", placeholder="Type something...")
if test_input:
    st.write(f"You typed: {test_input}")

# Test 2: Text area
test_area = st.text_area("Can you type in this text area?", placeholder="Type here...")
if test_area:
    st.write(f"You typed in area: {test_area}")

# Test 3: Button
if st.button("Click Me"):
    st.success("Button works!")

# Test 4: Session state
if 'counter' not in st.session_state:
    st.session_state.counter = 0

if st.button("Increment Counter"):
    st.session_state.counter += 1

st.write(f"Counter: {st.session_state.counter}")

# Test 5: Columns
col1, col2 = st.columns(2)
with col1:
    st.write("Column 1 works")
with col2:
    st.write("Column 2 works")

st.info("If you can see this and interact with the inputs above, Streamlit is working correctly!")
