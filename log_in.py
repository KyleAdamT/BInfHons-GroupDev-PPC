import streamlit as st
import string
from st_supabase_connection import SupabaseConnection

# initialise supabase connection
conn = st.connection("supabase_connection", type=SupabaseConnection)

# initialise individual auth session for user
supabase_auth = conn.session_client().auth

# initialise the user's session state variables
# set as false initially, will be set to true if login is successful
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user_info" not in st.session_state:
    st.session_state.user_info = None



if not st.session_state.logged_in:
    #custom css to center the login form and limit its width
    st.markdown(
        """
        <style>
        [data-testid="stSidebar"],
        [data-testid="stSidebarCollapsedControl"],
        [data-testid="collapsedControl"] {
            display: none;
        }

        [data-testid="stMainBlockContainer"] {
            max-width: 42rem;
            margin-left: auto;
            margin-right: auto;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.title("PPC Sign-In")
    st.info("Welcome to the PPC Sign-In page. Please enter your credentials below.", icon="ℹ️")

    #radio selector for login or sign up
    login_mode = st.radio("Choose Action:", ["Login", "Sign Up"], horizontal=True)

    if login_mode == "Sign Up":
        col1, col2 = st.columns(2)
        with col1:
            first_name = st.text_input("First Name:")
        with col2:
            last_name = st.text_input("Last Name:")
        username = st.text_input("Create Username:")
        phone = st.text_input("Phone Number:")
        
    email = st.text_input("Email:")
    if login_mode == "Sign Up":
        password = st.text_input("Password:", type="password", key="signup_password")
        password_repeat = st.text_input("Repeat Password:", type="password", key="signup_password_repeat")
    else:
        password = st.text_input("Password:", type="password")

    #login button and logic for login
    #references supabase auth to verify user credentials and retrieve user profile from the database
    if login_mode == "Login":
        if st.button("Log In", type="primary"):
            if email and password:
                try:
                    auth_session = supabase_auth.sign_in_with_password(
                        {"email": email, "password": password}
                    )

                    # identifies this person resides in public.users table.
                    auth_user_id = auth_session.user.id

                    profile_result = (
                        conn.session_client()
                        .table("users")
                        .select(
                            "user_id, first_name, last_name, username, "
                            "email, phone, role, vendor_id"
                        )
                        .eq("user_id", auth_user_id)
                        .single()
                        .execute()
                    )

                    profile = profile_result.data
                    #role validation to ensure only users with allowed roles can log in
                    if profile["role"] not in {"superuser", "manager", "employee"}:
                        raise ValueError("This account does not have an allowed role.")

                    if profile["role"] in {"manager", "employee"} and profile["vendor_id"] is None:
                        raise ValueError("This account is not assigned to a pharmacy.")

                    # set logged-in state only after the profile is fetched and validated.
                    st.session_state.logged_in = True
                    st.session_state.auth_user_id = auth_user_id
                    st.session_state.user_info = profile

                    st.success(f"Welcome back, {profile['first_name']}!")
                    st.switch_page("home.py")

                except Exception as e:
                    # if the auth succeeded but the profile was missing or invalid,
                    # don't leave this app session marked as logged in.
                    st.session_state.logged_in = False
                    st.session_state.auth_user_id = None
                    st.session_state.user_info = None
                    st.error(f"Login failed: {e}")
            else:
                st.warning("Please enter both email and password to log in.")

    
    
    
    #SIGN UP LOGIC BEING CONSIDERED FOR REMOVAL... FOR THE TIME BEING AT LEAST. 
    #COULD BE REPURPOSED FOR FUTURE USE? 
    #LIKE WHEN A MANAGER WANTS TO CREATE AN ACCOUNT FOR AN EMPLOYEE.


    #sign up button and logic for sign up
    #data inserted into connected supabase database
    #TODO: strengthen password requirements and validation (ex. minimum length, special characters, etc.)
    #TODO: handle case where user attempts to sign up with an email that is already registered
    elif login_mode == "Sign Up":
        if st.button("Sign Up", type="primary"):
            password_criteria = []
            #handle empty fields
            if not first_name.strip():
                password_criteria.append("First name cannot be empty.")
            if not last_name.strip():   
                password_criteria.append("Last name cannot be empty.")
            if not username.strip():
                password_criteria.append("Username cannot be empty.")
            if not email.strip():
                password_criteria.append("Email cannot be empty.")

            #check if phone number is exactly 10 digits and contains only numbers
            phone_digits = phone.strip()
            if not phone_digits.isdigit() or len(phone_digits) != 10:
                password_criteria.append("Phone number must be exactly 10 digits.")

            #handle empty password and password validation criteria
            if not password:
                password_criteria.append("Password cannot be empty.")
            else:
                if len(password) < 6:
                    password_criteria.append("Password must be at least 6 characters long.")
                if not any(character.islower() for character in password):
                    password_criteria.append("Password must contain at least one lowercase letter.")
                if not any(character.isupper() for character in password):
                    password_criteria.append("Password must contain at least one uppercase letter.")
                if not any(character.isdigit() for character in password):
                    password_criteria.append("Password must contain at least one digit.")
                if not any(character in string.punctuation for character in password):
                    password_criteria.append("Password must contain at least one special character.")

            #check if password and repeated password match
            if password != password_repeat:
                password_criteria.append("Passwords must match. Please re-enter your password.")

            #display password criteria warnings
            if password_criteria:
                st.warning("Please address the following issues before signing up:")
                for error in password_criteria:
                    st.write(f"- {error}")

            else:
                try:
                    #create a new user in the supabase auth system with the provided email and password, and store additional user data in the database    
                    signup_response = supabase_auth.sign_up({
                        "email": email.strip(),
                        "password": password,
                        "options": {
                            "data": {
                                "first_name": first_name.strip(),
                                "last_name": last_name.strip(),
                                "username": username.strip(),
                                "phone": phone_digits,
                            }
                        },
                    })
                    #fallback for auto login failure
                    if signup_response.session is None:
                        st.success(
                            "Account created, but automatic login was unavailable. Please log in."
                        )
                    else:
                        #attempts to retrieve the user's profile from the database after successful sign up and automatic login
                        try:
                            user_profile = (
                                conn.session_client()
                                .table("users")
                                .select("*") #grabs all columns from the users table
                                .eq("user_id", signup_response.session.user.id) #match column with newly created user's id
                                .single() #retrives a single row ONLY
                                
                                .execute() 
                            )
                        except Exception as e:
                            st.error(f"Account created, but automatic login failed: {e}")
                        else:
                            st.session_state.logged_in = True
                            st.session_state.user_info = user_profile.data
                            st.session_state.signup_success_message = (
                                f"Account created successfully. Welcome, "
                                f"{user_profile.data['first_name']}!"
                            )
                            st.switch_page("home.py")
                except Exception as e:
                    st.error(f"Sign up failed: {e}")