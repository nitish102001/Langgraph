import streamlit as st
from langgraph_back import chatbot, retrieve_all_threads
from langchain_core.messages import HumanMessage
import uuid

# **************************************** utility functions *************************

def generate_thread_id():
    thread_id = uuid.uuid4()
    return thread_id

def format_thread_title(text, max_length=40):
    """Turn the first user message into a short sidebar label."""
    title = " ".join(str(text).split())
    if not title:
        return "New chat"
    if len(title) > max_length:
        return title[:max_length].rstrip() + "…"
    return title

def get_first_user_message(thread_id):
    messages = load_conversation(thread_id)
    for msg in messages:
        if isinstance(msg, HumanMessage):
            return msg.content
    return None

def set_thread_title(thread_id, first_message):
    if "thread_titles" not in st.session_state:
        st.session_state["thread_titles"] = {}
    if thread_id not in st.session_state["thread_titles"]:
        st.session_state["thread_titles"][thread_id] = format_thread_title(first_message)

def thread_display_name(thread_id):
    """Return a human-readable chat name instead of the raw UUID."""
    if "thread_titles" not in st.session_state:
        st.session_state["thread_titles"] = {}

    if thread_id in st.session_state["thread_titles"]:
        return st.session_state["thread_titles"][thread_id]

    first_message = get_first_user_message(thread_id)
    if first_message:
        set_thread_title(thread_id, first_message)
        return st.session_state["thread_titles"][thread_id]

    return "New chat"

def sync_thread_titles():
    """Load display names for saved threads from their first user message."""
    for thread_id in st.session_state["chat_threads"]:
        thread_display_name(thread_id)

def reset_chat():
    thread_id = generate_thread_id()
    st.session_state['thread_id'] = thread_id
    add_thread(st.session_state['thread_id'])
    st.session_state['message_history'] = []

def add_thread(thread_id):
    if thread_id not in st.session_state['chat_threads']:
        st.session_state['chat_threads'].append(thread_id)

def load_conversation(thread_id):
    state = chatbot.get_state(config={'configurable': {'thread_id': thread_id}})
    # Check if messages key exists in state values, return empty list if not
    return state.values.get('messages', [])


# **************************************** Session Setup ******************************
if 'message_history' not in st.session_state:
    st.session_state['message_history'] = []

if 'thread_id' not in st.session_state:
    st.session_state['thread_id'] = generate_thread_id()

if 'chat_threads' not in st.session_state:
    st.session_state['chat_threads'] = retrieve_all_threads()

if 'thread_titles' not in st.session_state:
    st.session_state['thread_titles'] = {}

add_thread(st.session_state['thread_id'])
sync_thread_titles()


# **************************************** Sidebar UI *********************************

st.sidebar.title('LangGraph Good Quality ChatBot')

if st.sidebar.button('New Chat'):
    reset_chat()

st.sidebar.header('My Conversations')

for thread_id in st.session_state['chat_threads'][::-1]:
    label = thread_display_name(thread_id)
    if st.sidebar.button(label, key=f"thread_{thread_id}"):
        st.session_state['thread_id'] = thread_id
        messages = load_conversation(thread_id)

        temp_messages = []

        for msg in messages:
            if isinstance(msg, HumanMessage):
                role='user'
            else:
                role='assistant'
            temp_messages.append({'role': role, 'content': msg.content})

        st.session_state['message_history'] = temp_messages


# **************************************** Main UI ************************************

# loading the conversation history
for message in st.session_state['message_history']:
    with st.chat_message(message['role']):
        st.text(message['content'])

user_input = st.chat_input('Type here')

if user_input:

    if not st.session_state['message_history']:
        set_thread_title(st.session_state['thread_id'], user_input)

    # first add the message to message_history
    st.session_state['message_history'].append({'role': 'user', 'content': user_input})
    with st.chat_message('user'):
        st.text(user_input)

    #CONFIG = {'configurable': {'thread_id': st.session_state['thread_id']}}

    CONFIG = {
        "configurable": {"thread_id": st.session_state["thread_id"]},
        "metadata": {
            "thread_id": st.session_state["thread_id"]
        },
        "run_name": "chat_turn",
    }

    # first add the message to message_history
    with st.chat_message('assistant'):

        ai_message = st.write_stream(
            message_chunk.content for message_chunk, metadata in chatbot.stream(
                {'messages': [HumanMessage(content=user_input)]},
                config= CONFIG,
                stream_mode= 'messages'
            )
        )

    st.session_state['message_history'].append({'role': 'assistant', 'content': ai_message})