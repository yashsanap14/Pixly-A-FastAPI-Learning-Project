import streamlit as st
import requests
import base64
import urllib.parse

API_URL = "http://localhost:8000"
APP_NAME = "Pixly"
APP_TAGLINE = "Share your moments"

st.set_page_config(page_title=APP_NAME, page_icon="✨", layout="wide")

st.markdown(
    """
    <style>
    .pixly-hero { text-align: center; padding: 1.2rem 0 0.4rem 0; }
    .pixly-hero h1 { font-size: 3rem; margin-bottom: 0.2rem; letter-spacing: -1px; }
    .pixly-hero p { color: #6b7280; margin-top: 0; font-size: 1.05rem; }
    .pixly-card { padding: 0.6rem 0; }
    .pixly-meta { color: #6b7280; font-size: 0.9rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

if 'token' not in st.session_state:
    st.session_state.token = None
if 'user' not in st.session_state:
    st.session_state.user = None


def get_headers():
    """Return Authorization headers if a token is present."""
    if st.session_state.token:
        return {"Authorization": f"Bearer {st.session_state.token}"}
    return {}


def login_page():
    st.markdown(
        f"""
        <div class="pixly-hero">
            <h1>✨ {APP_NAME}</h1>
            <p>{APP_TAGLINE}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, center, _ = st.columns([1, 2, 1])
    with center:
        with st.container(border=True):
            st.subheader("Sign in or create an account")
            email = st.text_input("Email", placeholder="you@example.com")
            password = st.text_input("Password", type="password", placeholder="••••••••")

            if email and password:
                col1, col2 = st.columns(2)

                with col1:
                    if st.button("Sign in", type="primary", use_container_width=True):
                        login_data = {"username": email, "password": password}
                        response = requests.post(f"{API_URL}/auth/jwt/login", data=login_data)

                        if response.status_code == 200:
                            token_data = response.json()
                            st.session_state.token = token_data["access_token"]

                            user_response = requests.get(f"{API_URL}/users/me", headers=get_headers())
                            if user_response.status_code == 200:
                                st.session_state.user = user_response.json()
                                st.rerun()
                            else:
                                st.error("Could not load your profile.")
                        else:
                            st.error("Invalid email or password.")

                with col2:
                    if st.button("Create account", type="secondary", use_container_width=True):
                        signup_data = {"email": email, "password": password}
                        response = requests.post(f"{API_URL}/auth/register", json=signup_data)

                        if response.status_code == 201:
                            st.success("Account created! You can sign in now.")
                        else:
                            error_detail = response.json().get("detail", "Registration failed")
                            st.error(f"Registration failed: {error_detail}")
            else:
                st.caption("Enter an email and password to continue.")


def upload_page():
    st.title("New post")
    st.caption("Share an image or video with the community.")

    uploaded_file = st.file_uploader(
        "Choose a file",
        type=['png', 'jpg', 'jpeg', 'mp4', 'avi', 'mov', 'mkv', 'webm'],
    )
    caption = st.text_area("Caption", placeholder="Say something about your post…")

    if uploaded_file and st.button("Publish", type="primary", use_container_width=True):
        with st.spinner("Publishing…"):
            files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
            data = {"caption": caption}
            response = requests.post(f"{API_URL}/upload", files=files, data=data, headers=get_headers())

            if response.status_code == 200:
                st.success("Posted to your feed!")
                st.rerun()
            else:
                detail = response.json().get("detail", "Upload failed") if response.content else "Upload failed"
                st.error(f"Upload failed: {detail}")


def encode_text_for_overlay(text):
    """Encode text for ImageKit overlay - base64 then URL encode"""
    if not text:
        return ""
    # Base64 encode the text
    base64_text = base64.b64encode(text.encode('utf-8')).decode('utf-8')
    # URL encode the result
    return urllib.parse.quote(base64_text)


def create_transformed_url(original_url, transformation_params, caption=None):
    if caption:
        encoded_caption = encode_text_for_overlay(caption)
        # Add text overlay at bottom with semi-transparent background
        text_overlay = f"l-text,ie-{encoded_caption},ly-N20,lx-20,fs-100,co-white,bg-000000A0,l-end"
        transformation_params = text_overlay

    if not transformation_params:
        return original_url

    parts = original_url.split("/")

    imagekit_id = parts[3]
    file_path = "/".join(parts[4:])
    base_url = "/".join(parts[:4])
    return f"{base_url}/tr:{transformation_params}/{file_path}"


def feed_page():
    st.title("Your feed")
    st.caption("Latest posts from everyone on Pixly.")

    response = requests.get(f"{API_URL}/feed", headers=get_headers())
    if response.status_code == 200:
        posts = response.json()["posts"]

        if not posts:
            st.info("No posts yet — be the first to share something!")
            return

        for post in posts:
            with st.container(border=True):
                col1, col2 = st.columns([4, 1])
                with col1:
                    st.markdown(
                        f"**{post['email']}**  \n"
                        f"<span class='pixly-meta'>{post['created_at'][:10]}</span>",
                        unsafe_allow_html=True,
                    )
                with col2:
                    if post.get('is_owner', False):
                        if st.button("Delete", key=f"delete_{post['id']}", help="Delete this post", use_container_width=True):
                            response = requests.delete(f"{API_URL}/posts/{post['id']}", headers=get_headers())
                            if response.status_code == 200:
                                st.success("Post deleted.")
                                st.rerun()
                            else:
                                st.error("Could not delete the post.")

                caption = post.get('caption', '')
                if post['file_type'] == 'image':
                    uniform_url = create_transformed_url(post['url'], "", caption)
                    st.image(uniform_url, width=300)
                else:
                    uniform_video_url = create_transformed_url(post['url'], "w-400,h-200,cm-pad_resize,bg-blurred")
                    st.video(uniform_video_url, width=300)
                    if caption:
                        st.caption(caption)
    else:
        st.error("Could not load the feed.")


if st.session_state.user is None:
    login_page()
else:
    st.sidebar.markdown(f"### ✨ {APP_NAME}")
    st.sidebar.caption(f"Signed in as **{st.session_state.user['email']}**")

    if st.sidebar.button("Sign out", use_container_width=True):
        st.session_state.user = None
        st.session_state.token = None
        st.rerun()

    st.sidebar.markdown("---")
    page = st.sidebar.radio("Navigate", ["Feed", "New post"])

    if page == "Feed":
        feed_page()
    else:
        upload_page()