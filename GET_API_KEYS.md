# Job-source keys — all FREE and OPTIONAL

**You do not need any keys to use this tool.** With nothing set up, it already
finds **remote** jobs. There is no paid service anywhere in this app.

Add the free keys below only if you want more coverage. None of them charge you;
none need a credit card for the free tier.

---

## Adzuna — free, adds LOCAL jobs near Mauldin (recommended)

This is what searches within 20 miles of Mauldin, SC.

1. Go to **https://developer.adzuna.com**
2. Click **Sign up** / **Register** and confirm your email.
3. Open your **Dashboard**. You'll see an **Application ID** and an **Application Key**.
4. Copy both.
5. Right-click `.env` → **Open with Notepad**, and paste them like this
   (no spaces, no quotes):
   ```
   ADZUNA_APP_ID=1a2b3c4d
   ADZUNA_APP_KEY=9z8y7x6w5v4u3t2s1r0q
   ```
6. Save the file.

## RapidAPI / JSearch — free, adds Indeed & LinkedIn listings (optional)

1. Go to **https://rapidapi.com** and **Sign Up**.
2. Search **JSearch** (by Letscrape) and open it.
3. **Pricing** tab → choose the **Basic** plan (**$0 / free**).
4. **Endpoints** tab → copy the value next to the **`X-RapidAPI-Key`** header.
5. Paste it into `.env`:
   ```
   RAPIDAPI_KEY=0f9e8d7c6b5a...
   ```
6. Save the file.

---

That's everything — no paid keys, no Claude/Anthropic account needed anymore.
After saving `.env`, double-click **`start.bat`** and click **Find new jobs**.
