# How to Connect to Notion MCP (Beta)

This guide explains step by step how to connect to **Notion MCP (Beta)** and get an access token.  
Everything is written in simple terms.

---

## Step 1: Register the App  
We first tell Notion that we want to use an app.  
After registration, Notion gives us a **client ID** and a **client secret**.  
Think of this as a username and password for the app.

---

## Step 2: Generate a Code Challenge  
Next, we create a random key (called a verifier) and from it, another key (called a challenge).  
This is a security step that ensures only our app can complete the login.  

---

## Step 3: Open the Browser and Login  
We open a special Notion login page in the browser.  
Here, the user signs in and approves the connection.  
Once done, Notion sends us back to our redirect link with a **code** in the URL.  
This code is like a ticket that proves the user successfully logged in.  

---

## Step 4: Exchange the Code for Tokens  
With the code and the verifier from Step 2, we ask Notion for tokens.  
Notion gives us two things:  
- An **access token** (used to talk to Notion)  
- A **refresh token** (used to get a new access token when it expires)  

---

## Step 5: Use the Token to Connect  
Finally, we use the access token to connect with Notion MCP.  
This token is included in requests whenever we want to interact with Notion.  
If the token expires, we can use the refresh token to get a new one without logging in again.  

---

✅ Done! You are now connected to Notion MCP.
