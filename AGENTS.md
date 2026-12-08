

# AI Social Media Agent

## Project Overview

AI Social Media Agent generates branded social media content for Khadejah Collection.

The project uses Google's Gemini AI model to create posts for three platforms:
- LinkedIn
- X
- Instagram

It also includes a human approval workflow using Gmail.

## Brand Information

Brand: Khadejah Collection

Business: Online clothing retail

Website: https://khadejahcollection.com

The brand focuses on original branded clothing.

Brand personality:
- Elegant
- Trustworthy
- Welcoming

## Technologies

- Python
- Google Gemini API
- Google GenAI Python SDK
- JSON
- Gmail SMTP
- Python HTTP Server

## Main Workflow

1. The user enters a content idea.
2. The application loads brand information from brand_brief.json.
3. Gemini generates three platform-specific posts.
4. The application validates the generated output.
5. The X post must contain fewer than 280 characters.
6. Drafts are saved in posts.json.
7. An approval email is sent through Gmail.
8. The user reviews the posts and selects Approve or Reject.
9. The application records the decision in approval.json.
10. Approved posts are saved in approved_posts.json.
11. Rejected posts do not proceed to the next stage.

## Human Approval

The application uses Gmail SMTP to send approval emails.

The email contains:
- LinkedIn draft
- X draft
- Instagram draft
- Approve link
- Reject link

A local Python HTTP server receives the approval decision.

The approval links work on the same computer where the Python program is running.

The application waits for a maximum of 15 minutes.

## Brand Voice

The generated content must:
- Follow the brand personality and tone.
- Use simple, attractive and natural English.
- Promote the brand's actual products.
- Include suitable calls to action.
- Avoid prohibited words.
- Never invent prices, discounts or product claims.

## Environment Variables

API keys and email credentials are stored in .env.

The .env file must never be committed to GitHub.

## How to Run

Install dependencies:

pip install -r requirements.txt

Add the required credentials to .env.

Run:

python main.py

## Output Files

- posts.json: Generated draft posts.
- approved_posts.json: Posts approved by the human reviewer.
- approval.json: Approval decision and timestamp.

## Security

- Never expose API keys or Gmail App Passwords.
- Keep .env excluded through .gitignore.
- Do not publish or schedule posts without human approval.



# AI Social Media Post Generator

## What This Project Does

This project takes one idea and a tone from the user and generates three social media posts.

It creates:
- A professional LinkedIn post.
- A short X post.
- An Instagram caption with hashtags.

The output is returned in JSON format with three fields:
linkedin, x, and instagram.

## AI Model

This project uses Google's Gemini model.

Model: gemini-3.6-flash

The Google GenAI Python library is used to connect to Gemini.

## How to Run

1. Install Python.
2. Install the required packages:

   pip install -r requirements.txt

3. Add your Gemini API key to the .env file.
4. Run the program:

   python main.py

5. Enter an idea and tone when requested.

## Prompt Instructions

The prompt tells Gemini to act as a professional social media content writer.

It instructs the model to:
- Write professionally for LinkedIn.
- Keep X posts under 280 characters.
- Write Instagram captions with relevant hashtags.
- Return structured JSON with all three platform fields.

## Validation

Python checks the X post length.

If the X post contains 280 or more characters, the program raises an error.

## Output

The generated posts are saved in posts.json.

Each new successful run replaces the previous output.

