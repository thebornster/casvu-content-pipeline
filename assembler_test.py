import streamlit as st
import resend

# --- Integration Function ---
def deliver_campaign(target_email, api_key, text_content='', image_bytes=None, video_bytes=None):
    """
    Assembles and delivers a campaign report via email using the Resend API.
    This function is self-contained and can be imported by other modules.

    Args:
        target_email (str): The recipient's email address.
        api_key (str): The Resend API key.
        text_content (str, optional): The text content for the campaign. Defaults to ''.
        image_bytes (bytes, optional): The bytes of the image attachment. Defaults to None.
        video_bytes (bytes, optional): The bytes of the video attachment. Defaults to None.

    Returns:
        bool: True if the email was sent successfully, False otherwise.
    """
    try:
        resend.api_key = api_key
        
        image_section_html = ""
        if image_bytes:
            image_section_html = """
            <h3 style="color: #2E3A59; border-top: 1px solid #E2E8F0; padding-top: 20px;">Today's Recommended Visual Asset</h3>
            <p style="font-size: 15px; font-style: italic;">An image asset has been attached to this email for your review.</p>
            <a href="http://localhost:8501/?action=approve_image" style="background-color: #2196F3; color: white; padding: 10px 15px; text-align: center; text-decoration: none; display: inline-block; border-radius: 5px; font-size: 14px;"> Approve Image</a>
            """

        # Assemble the HTML report
        html_report = f"""
        <html>
            <body style="font-family: Arial, sans-serif; color: #333333; max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #2E3A59; border-bottom: 2px solid #2E3A59; padding-bottom: 10px;">Your Daily AI Brand Report</h2>
                <p style="font-size: 16px;">Good morning! Here is your generated campaign content for approval. Visual assets are included as attachments.</p>
                
                <div style="background-color: #F7F9FC; padding: 20px; border-radius: 8px; margin-bottom: 25px;">
                    <h3 style="margin-top: 0; color: #4CAF50;">Generated Text Content</h3>
                    <p style="font-size: 15px; font-style: italic;">"{text_content}"</p>
                    <a href="http://localhost:8501/?action=approve&post=1" style="background-color: #4CAF50; color: white; padding: 10px 15px; text-align: center; text-decoration: none; display: inline-block; border-radius: 5px; font-size: 14px;"> Approve Campaign</a>
                    {image_section_html}
                </div>
                
                <p style="font-size: 12px; color: #888888; margin-top: 30px; text-align: center;">
                    Generated autonomously by your CasvuAI Pipeline.
                </p>
            </body>
        </html>
        """
        
        # Prepare attachments
        attachments = []
        if image_bytes:
            attachments.append({"filename": "generated_image.png", "content": list(image_bytes)})
        if video_bytes:
            attachments.append({"filename": "generated_video.mp4", "content": list(video_bytes)})
            
        # Prepare and send the email
        params = {
            "from": "onboarding@resend.dev",
            "to": [target_email],
            "subject": "🚀 Your Daily CasvuAI Brand Report",
            "html": html_report,
            "attachments": attachments,
        }
        resend.Emails.send(params)
        return True
    except Exception as e:
        st.error(f"❌ Delivery Failed: {e}")
        return False

# --- UI: The Final Report Assembler & Delivery Engine ---
st.title("📬 Final Report Assembler & Delivery Engine")
st.markdown("Use this to mock the outputs from the Content Generator and test the email delivery.")

# --- Routing Logic ---
query_params = st.query_params
action = query_params.get('action')

if action in ['approve', 'approve_image']:
    # --- 'Success & Publish' View ---
    if action == 'approve':
        post_number = query_params.get('post')
        st.success(f'Post Option {post_number} Approved!')
    elif action == 'approve_image':
        st.success(' Visual Asset Approved!')
    
    st.subheader("Publish to Socials")
    st.checkbox("LinkedIn", value=True)
    st.checkbox("Twitter")
    st.checkbox("Instagram", value=True)
    
    if st.button("Publish Now", type="primary", use_container_width=True):
        st.balloons()
        st.success("🎉 Published to all selected platforms!")

else:
    # --- Original App Logic: Generator & Sender ---
    
    # Sidebar for API Configuration
    st.sidebar.header("Engine Configuration")
    resend_api_key = st.sidebar.text_input("Resend API Key", type="password", help="Paste your key from resend.com")
    client_inbox = st.sidebar.text_input("Client Inbox (Your Email)", value="your_registration_email@example.com") 

    st.subheader("1. Upload Generated Content")
    st.caption("Upload the assets generated by the pipeline.")

    # File uploaders for content
    uploaded_text_file = st.file_uploader("Upload Text Content", type=['txt'])
    uploaded_image_file = st.file_uploader("Upload Image Asset", type=['png', 'jpg', 'jpeg'])
    uploaded_video_file = st.file_uploader("Upload Video Asset", type=['mp4'])

    # Display uploaded content
    text_content = ""
    if uploaded_text_file:
        text_content = uploaded_text_file.getvalue().decode('utf-8')
        st.text_area("Uploaded Text", text_content, height=150, disabled=True)
    
    if uploaded_image_file:
        st.image(uploaded_image_file, caption="Uploaded Image Preview")
        
    if uploaded_video_file:
        st.video(uploaded_video_file)

    # --- Logic: The Email Engine ---
    st.subheader("2. Assemble and Deliver")

    if st.button("Generate Daily Report & Send Email", type="primary"):
        if not resend_api_key:
            st.error("⚠️ Please enter your Resend API Key in the sidebar first.")
        elif client_inbox == "your_registration_email@example.com":
            st.error("⚠️ Please update the Client Inbox to your actual email address.")
        else:
            with st.spinner("Connecting to Resend API and firing email..."):
                image_bytes = uploaded_image_file.getvalue() if uploaded_image_file else None
                video_bytes = uploaded_video_file.getvalue() if uploaded_video_file else None
                
                success = deliver_campaign(
                    target_email=client_inbox,
                    api_key=resend_api_key,
                    text_content=text_content,
                    image_bytes=image_bytes,
                    video_bytes=video_bytes
                )
                
                if success:
                    st.success("✅ Delivery Successful! Check your inbox.")
