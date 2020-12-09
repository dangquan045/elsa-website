Making the Authorization Request
Step 1: 
Paste the link to website:
https://accounts.zoho.com/oauth/v2/auth?scope=ZohoCRM.users.ALL,ZohoCRM.org.ALL,ZohoCRM.settings.ALL,ZohoCRM.modules.ALL,ZohoCRM.coql.READ&response_type=code&client_id=1000.6TPSAYSIWIUXJ8MHPTEWEEQ9X58K6H&redirect_uri=https://www.elsaspeak.com/appspecial&access_type=offline
And choose the servers for application.

Step 2:
Copy ?code=1000.057dc1fa188e7d72216c9df7ba4f9b9f.922187e0d3d4416cee240f7b54c4a7e1 from url

Generating Refresh Tokens
POST: https://accounts.zoho.com/oauth/v2/token?client_id=1000.U4SSYSL0AOFNANRYTUXPUT1844V17H&client_secret=f54509af8f06bd278baaee519e0c3255f5375ea495&grant_type=authorization_code&redirect_uri=https://www.elsaspeak.com/appspecial&code=1000.ee755762c353d44490d4d1680cc711b3.bb11a0e84e0f242b6b31ec9647161e18
To get refresh token

Generating Tokens
POST: https://accounts.zoho.com/oauth/v2/token?refresh_token={refresh_token}&client_id={client_id}&client_secret={client_secret}&grant_type=refresh_token



NOTE:
Note:
A "User" in an organization can have a maximum of 20 refresh tokens. And each refresh token can have a maximum of 30 active access tokens (non expired).

When a user creates a 31st access token, the system deletes the first created access token. Similarly, when the user creates the 21st refresh token, the system deletes the first created refresh token.

You can only generate a maximum of five refresh tokens in a minute.

We have provided with a sample test OAuth in all the examples, so that you can test any example on your own. You can replace the sample OAuth Token with your actual token to test requests from your CRM account.

For applications with multiple organizations, the refresh tokens generated for one organization in an environment cannot be used for another organization. For instance, you cannot use the refresh token generated for an organization in the Production environment to generate access tokens for the organizations in the sandbox or developer accounts.
