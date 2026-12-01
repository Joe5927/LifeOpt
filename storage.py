"""LifeOpt cloud persistence: one authenticated client per Streamlit session."""
from datetime import datetime, timezone
import json
import streamlit as st
from supabase import create_client


def _new_client():
    return create_client(st.secrets['SUPABASE_URL'], st.secrets['SUPABASE_KEY'])


def register(email, password):
    if not email.strip() or len(password) < 10:
        raise ValueError('Invalid email or password length')
    # Separate temporary client: sign-up must not replace a logged-in session.
    client = _new_client()
    client.auth.sign_up({'email': email.strip(), 'password': password})


def login(email, password):
    client = _new_client()
    response = client.auth.sign_in_with_password({
        'email': email.strip(), 'password': password
    })
    if not response.user or not response.session:
        raise ValueError('Authentication failed')
    st.session_state['_supabase_client'] = client
    return str(response.user.id)


def _authenticated_client(user_id):
    client = st.session_state.get('_supabase_client')
    if client is None:
        raise RuntimeError('Please sign in again')
    session = client.auth.get_session()
    if session is None or str(session.user.id) != str(user_id):
        raise RuntimeError('Invalid session')
    return client


def load(user_id):
    client = _authenticated_client(user_id)
    response = (client.table('lifeopt_data').select('data')
                .eq('user_id', user_id).limit(1).execute())
    return response.data[0]['data'] if response.data else {}


def save(user_id, data):
    client = _authenticated_client(user_id)
    # Reject non-JSON values rather than silently corrupting stored data.
    payload = json.loads(json.dumps(data, ensure_ascii=False, allow_nan=False))
    client.table('lifeopt_data').upsert({
        'user_id': user_id,
        'data': payload,
        'updated_at': datetime.now(timezone.utc).isoformat()
    }, on_conflict='user_id').execute()


def logout():
    client = st.session_state.pop('_supabase_client', None)
    if client is not None:
        client.auth.sign_out()
