from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/calendar"]

flow = InstalledAppFlow.from_client_secrets_file(
    "token.json",
    SCOPES
)

# you will need a token from google to do this

# THIS script downloads credentials.json that's needed to use google calendar

# create a project and open https://console.cloud.google.com/apis/credentials

# YOU SHOULD CREATE a desktop 2oth or it wont work and you will get errors

creds = flow.run_local_server(port=0)

with open("credentials.json", "w") as credentials:
    credentials.write(creds.to_json())

print("✅ credentials.json created successfully!")