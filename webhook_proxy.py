import requests
import streamlit as st
import json

def call_webhook(webhook_type, data):
    """
    Server-side proxy for webhook calls to bypass browser interception
    """
    webhooks = {
        "changes": st.secrets.get("N8N_WEBHOOK", "https://n8n.miahewett.com/webhook/script-idea-changes"),
        "approval": st.secrets.get("APPROVAL_WEBHOOK", "https://n8n.miahewett.com/webhook/script-approval")
    }
    
    try:
        url = webhooks.get(webhook_type)
        if not url:
            return False, "Invalid webhook type"
            
        # Debug output
        print(f"[WEBHOOK] Calling {webhook_type} webhook: {url}")
        print(f"[WEBHOOK] Data: {json.dumps(data, indent=2)[:200]}...")
            
        # Add headers to bypass potential CORS issues
        headers = {
            'Content-Type': 'application/json',
            'User-Agent': 'Streamlit-App/1.0',
            'Accept': 'application/json'
        }
        
        response = requests.post(
            url,
            json=data,
            headers=headers,
            timeout=60,
            verify=True  # Ensure SSL verification
        )
        
        return True, {
            "status": response.status_code,
            "text": response.text[:200] if response.text else "No response body"
        }
        
    except requests.exceptions.Timeout:
        return False, "Request timed out"
    except requests.exceptions.ConnectionError:
        return False, "Connection error - webhook may be down"
    except Exception as e:
        return False, f"Error: {str(e)}"
