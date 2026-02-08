"""
API Keys Configuration Page
Secure management of API credentials for various LLM providers
"""

import streamlit as st
import json
import os
from pathlib import Path

# Page configuration
st.set_page_config(
    page_title="API Keys Configuration",
    page_icon="📋",
    layout="wide"
)

# Configuration directory
CONFIG_DIR = Path("config")
CONFIG_DIR.mkdir(exist_ok=True)
API_KEYS_FILE = CONFIG_DIR / "api_keys.json"

def load_api_keys():
    """Load API keys from configuration file"""
    if API_KEYS_FILE.exists():
        with open(API_KEYS_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_api_keys(keys):
    """Save API keys to configuration file"""
    with open(API_KEYS_FILE, 'w') as f:
        json.dump(keys, f, indent=2)

def mask_key(key):
    """Mask API key for display"""
    if not key or len(key) < 8:
        return "Not set"
    return f"{key[:8]}...{key[-4:]}"

def main():
    st.title("API Keys Configuration")
    st.markdown("Configure your API keys for various LLM providers. Keys are stored locally and never shared.")
    
    # Load existing keys
    api_keys = load_api_keys()
    
    # Initialize session state for API keys if not present
    if 'api_keys' not in st.session_state:
        st.session_state.api_keys = api_keys
    
    st.markdown("---")
    
    # OpenAI Configuration
    with st.expander("OpenAI (GPT-5 nano)", expanded=True):
        st.markdown("""
        **Models Available**: GPT-5 nano 
        **Get API Key**: [https://platform.openai.com/api-keys](https://platform.openai.com/api-keys)
        """)
        
        current_openai = api_keys.get('openai', '')
        openai_key = st.text_input(
            "OpenAI API Key",
            value=current_openai,
            type="password",
            key="openai_input",
            placeholder="sk-..."
        )
        
        if current_openai:
            st.success(f"[CONFIGURED] Current key: {mask_key(current_openai)}")
    
    # Anthropic Configuration
    with st.expander("Anthropic (Claude)", expanded=True):
        st.markdown("""
        **Models Available**: Claude 3.5 Sonnet, Claude 3 Opus, Claude 3 Haiku  
        **Get API Key**: [https://console.anthropic.com/](https://console.anthropic.com/)
        """)
        
        current_anthropic = api_keys.get('anthropic', '')
        anthropic_key = st.text_input(
            "Anthropic API Key",
            value=current_anthropic,
            type="password",
            key="anthropic_input",
            placeholder="sk-ant-..."
        )
        
        if current_anthropic:
            st.success(f"[CONFIGURED] Current key: {mask_key(current_anthropic)}")
    
    # Google Configuration
    with st.expander("Google (Gemini)", expanded=True):
        st.markdown("""
        **Models Available**: Gemini 2.5 Flash Lite
        **Get API Key**: [https://makersuite.google.com/app/apikey](https://makersuite.google.com/app/apikey)
        """)
        
        current_google = api_keys.get('google', '')
        google_key = st.text_input(
            "Google API Key",
            value=current_google,
            type="password",
            key="google_input",
            placeholder="AI..."
        )
        
        if current_google:
            st.success(f"[CONFIGURED] Current key: {mask_key(current_google)}")
    
    # Additional providers (for future use)
    with st.expander("Other Providers (Optional)", expanded=False):
        st.markdown("""
        Additional providers can be configured here for future experiments.
        """)
        
        current_other = api_keys.get('other', {})
        
        cohere_key = st.text_input(
            "Cohere API Key (Optional)",
            value=current_other.get('cohere', ''),
            type="password",
            key="cohere_input",
            placeholder="..."
        )
        
        huggingface_key = st.text_input(
            "HuggingFace API Key (Optional)",
            value=current_other.get('huggingface', ''),
            type="password",
            key="huggingface_input",
            placeholder="hf_..."
        )
    
    st.markdown("---")
    
    # Save buttons
    col1, col2, col3 = st.columns([1, 1, 2])
    
    with col1:
        if st.button("Save All Keys", type="primary", use_container_width=True):
            new_keys = {
                'openai': openai_key,
                'anthropic': anthropic_key,
                'google': google_key,
                'other': {
                    'cohere': cohere_key,
                    'huggingface': huggingface_key
                }
            }
            save_api_keys(new_keys)
            st.session_state.api_keys = new_keys
            st.success("API keys saved successfully!")
            st.rerun()
    
    with col2:
        if st.button("Reset", use_container_width=True):
            st.rerun()
    
    # Status overview
    st.markdown("---")
    st.subheader("Configuration Status")
    
    status_col1, status_col2, status_col3 = st.columns(3)
    
    with status_col1:
        openai_status = "Configured" if api_keys.get('openai') else "Not configured"
        st.metric("OpenAI", openai_status)
    
    with status_col2:
        anthropic_status = "Configured" if api_keys.get('anthropic') else "Not configured"
        st.metric("Anthropic", anthropic_status)
    
    with status_col3:
        google_status = "Configured" if api_keys.get('google') else "Not configured"
        st.metric("Google", google_status)
    
    # Warning if no keys configured
    if not any([api_keys.get('openai'), api_keys.get('anthropic'), api_keys.get('google')]):
        st.warning("WARNING: Please configure at least one API key to use the validation pipeline.")
    
    # Security notice
    st.markdown("---")
    st.info("""
    **Security Notice**:
    - API keys are stored locally in `config/api_keys.json`
    - This file is excluded from version control via `.gitignore`
    - Never commit or share your API keys
    - Revoke keys immediately if they are exposed
    """)

if __name__ == "__main__":
    main()
