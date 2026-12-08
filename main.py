
import os
import json
import html
import secrets
import time
import smtplib
import time
import base64
import urllib.request
import socket
import ipaddress
from html.parser import HTMLParser
from google import genai
from groq import Groq
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse, parse_qs
from http.server import BaseHTTPRequestHandler, HTTPServer
from email.message import EmailMessage

from dotenv import load_dotenv
from google import genai
from google.genai import types


# --------------------------------------------------
# WEBSITE CONTENT EXTRACTION
# --------------------------------------------------

class WebsiteTextExtractor(HTMLParser):

    def __init__(self):
        super().__init__()
        self.text_parts = []
        self.skip_tags = {
            "script", "style", "nav", "footer",
            "header", "svg", "noscript"
        }
        self.skip_stack = []

    def handle_starttag(self, tag, attrs):

        if tag in self.skip_tags:
            self.skip_stack.append(tag)

    def handle_endtag(self, tag):

        if tag in self.skip_stack:
            self.skip_stack.remove(tag)

    def handle_data(self, data):

        if not self.skip_stack:
            cleaned = data.strip()

            if cleaned:
                self.text_parts.append(cleaned)


def extract_website_content(url):

    print("\nExtracting content from website...")

    parsed_url = urlparse(url)

    if parsed_url.scheme not in ("http", "https"):
        raise ValueError("Please enter a valid HTTP or HTTPS website URL.")

    if not parsed_url.hostname:
        raise ValueError("The website URL is invalid.")

    # Prevent requests to private or local network addresses.
    addresses = socket.getaddrinfo(
        parsed_url.hostname,
        None
    )

    for address in addresses:
        ip = ipaddress.ip_address(address[4][0])

        if not ip.is_global:
            raise ValueError("Private or local website addresses are not allowed.")

    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0"
        }
    )

    with urllib.request.urlopen(
        request,
        timeout=15
    ) as response:

        final_url = urlparse(response.geturl())

        if final_url.scheme not in ("http", "https"):
            raise ValueError("The website redirected to an unsupported URL.")

        content_type = response.headers.get("Content-Type", "")

        if "text/html" not in content_type.lower():
            raise ValueError("The provided link does not contain an HTML webpage.")

        html_content = response.read(2_000_000).decode(
            "utf-8",
            errors="ignore"
        )

    parser = WebsiteTextExtractor()
    parser.feed(html_content)

    website_text = " ".join(parser.text_parts)

    website_text = html.unescape(website_text)
    website_text = " ".join(website_text.split())

    if len(website_text) < 100:
        raise ValueError("Not enough readable content was found on this webpage.")

    # Limit extracted content to keep the AI prompt manageable.
    website_text = website_text[:6000]

    print("Website content extracted successfully!")

    return website_text

# --------------------------------------------------
# 1. LOAD ENVIRONMENT VARIABLES
# --------------------------------------------------

BASE_DIR = Path(__file__).parent

load_dotenv(BASE_DIR / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")

SMTP_EMAIL = os.getenv("SMTP_EMAIL")
SMTP_APP_PASSWORD = os.getenv("SMTP_APP_PASSWORD")
APPROVAL_EMAIL = os.getenv("APPROVAL_EMAIL")

if not API_KEY:
    raise ValueError("Gemini API key is missing in .env")

if not SMTP_EMAIL or not SMTP_APP_PASSWORD or not APPROVAL_EMAIL:
    raise ValueError("Gmail settings are missing in .env")

client = genai.Client(api_key=API_KEY)


# --------------------------------------------------
# 2. LOAD BRAND INFORMATION
# --------------------------------------------------

def load_brand_brief():
    """Read brand information from brand_brief.json."""

    file_path = BASE_DIR / "brand_brief.json"

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


# --------------------------------------------------
# 3. CREATE AI PROMPT
# --------------------------------------------------



def create_prompt(idea, brand):

    # Load real Khadejah Collection Instagram examples.
    examples_path = BASE_DIR / "brand_examples.json"

    with open(examples_path, "r", encoding="utf-8") as file:
        examples_data = json.load(file)

    brand_examples = json.dumps(
        examples_data.get("examples", []),
        ensure_ascii=False,
        indent=4
    )

    prompt = f"""
    You are a creative and professional social media content writer
    for Khadejah Collection.

    Your task is to create three original social media posts.

    BRAND INFORMATION:
    {json.dumps(brand, indent=4, ensure_ascii=False)}

    REAL BRAND WRITING EXAMPLES:
    The following captions were collected from the official
    Khadejah Collection Instagram account.

    {brand_examples}

    LEARN THE BRAND'S WRITING STYLE:

    Study the real examples carefully.

    Learn these characteristics:

    - Elegant, sophisticated and welcoming language.
    - Attractive uppercase collection headlines.
    - Short, graceful opening sentences.
    - Simple but premium-sounding vocabulary.
    - Words such as elegance, timeless, exquisite,
      luxurious, graceful and sophistication.
    - Relevant emojis such as ✨, 🤎, 🤍 and 🌸.
    - Short paragraphs with good spacing.
    - Focus on fabrics, embroidery, colours,
      collection details and Pakistani fashion.
    - Promotional language that feels natural and polished.

    IMPORTANT BRAND RULES:

    - Use the examples as writing-style references only.
    - Never copy existing captions word for word.
    - Create fresh and original content.
    - Khadejah Collection is a retailer of original
      branded clothing.
    - Do not falsely claim that Khadejah Collection
      designed or manufactured another brand's products.
    - Do not invent product details, prices, discounts,
      availability or collection names.
    - Do not invent fabric or embroidery details.

    CONTENT IDEA:
    {idea}

    WRITING GUIDELINES:

    - Understand the brand identity and target audience.
    - Write naturally and creatively in your own words.
    - Avoid repetitive phrases and unnatural wording.
    - Make the content engaging, clear and authentic.
    - Promote the brand's actual products.
    - Never use words listed in words_to_avoid.
    - Include at least one exact call-to-action phrase
      from the brand's call_to_action list in every post.

    PLATFORM RULES:

    1. LinkedIn:
    - Professional and informative.
    - Maintain the brand's elegant personality.
    - Use short, readable paragraphs.
    - Maximum 3000 characters.

    2. X:
    - Short, interesting and engaging.
    - Preserve the brand's premium tone.
    - MUST be under 280 characters.

    3. Instagram:
    - Follow the writing style of the real Instagram examples.
    - Use an attractive collection headline when appropriate.
    - Include relevant emojis and hashtags.
    - Maximum 2200 characters.
    - Include a suitable call to action.

    Return ONLY valid JSON in this exact structure:

    {{
        "linkedin": "LinkedIn post here",
        "x": "X post here",
        "instagram": "Instagram caption here"
    }}

    Do not add explanations outside the JSON.
    """

    return prompt


# --------------------------------------------------
# 4. GENERATE SOCIAL MEDIA POSTS
# --------------------------------------------------



def generate_posts(idea, brand):
    prompt = create_prompt(idea, brand)

    groq_client = Groq(
        api_key=os.getenv("GROQ_API_KEY")
    )

    groq_model = os.getenv(
        "GROQ_MODEL",
        "openai/gpt-oss-20b"
    )

    print("\nGenerating posts using Groq...")

    response = groq_client.chat.completions.create(
        model=groq_model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a professional social media content "
                    "writer. Follow the user's instructions carefully. "
                    "Return only a valid JSON object with exactly "
                    "three string fields: linkedin, x, instagram. "
                    "Do not include Markdown or explanations."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        response_format={"type": "json_object"},
        temperature=0.7,
        max_completion_tokens=6000
    )

    response_text = response.choices[0].message.content

    if not response_text:
        raise ValueError("Groq returned an empty response.")

    posts = json.loads(response_text)

    required_fields = ["linkedin", "x", "instagram"]

    for field in required_fields:
        if field not in posts or not isinstance(posts[field], str):
            raise ValueError(f"Missing or invalid field: {field}")

    x_length = len(posts["x"])

    print(f"\nX post character count: {x_length}")

    if x_length >= 280:
        raise ValueError(
            "X post is too long! It must be under 280 characters."
        )

    print("All three social media posts generated successfully!")

    return posts


# --------------------------------------------------
# 5. EVALUATE GENERATED SOCIAL MEDIA POSTS
# --------------------------------------------------


# --------------------------------------------------
# 5. EVALUATE GENERATED SOCIAL MEDIA POSTS
# --------------------------------------------------

def evaluate_posts(posts, brand):
    """Evaluate basic requirements and flag tone for human review."""

    required_platforms = ["linkedin", "x", "instagram"]

    banned_words = [
        word.lower()
        for word in brand.get("words_to_avoid", [])
    ]

    calls_to_action = [
        phrase.lower()
        for phrase in brand.get("call_to_action", [])
    ]

    platform_limits = {
        "linkedin": 3000,
        "x": 279,
        "instagram": 2200
    }

    evaluation_results = {}

    for platform in required_platforms:

        post = posts.get(platform, "")

        checks = {
            "post_exists": isinstance(post, str) and bool(post.strip()),
            "platform_length": False,
            "banned_words": False,
            "call_to_action": False
        }

        issues = []
        warnings = []

        if checks["post_exists"]:

            post_length = len(post)

            checks["platform_length"] = (
                post_length <= platform_limits[platform]
            )

            if not checks["platform_length"]:
                issues.append(
                    f"Post has {post_length} characters. "
                    f"Maximum allowed: {platform_limits[platform]}."
                )

            post_lower = post.lower()

            found_banned_words = [
                word for word in banned_words
                if word in post_lower
            ]

            checks["banned_words"] = not found_banned_words

            if found_banned_words:
                issues.append(
                    "Banned words found: "
                    + ", ".join(found_banned_words)
                )

            checks["call_to_action"] = any(
                phrase in post_lower
                for phrase in calls_to_action
            )

            if not checks["call_to_action"]:
                issues.append(
                    "No approved call-to-action phrase found."
                )

            warnings.append(
                "Review brand tone and natural writing manually."
            )

        else:
            issues.append("Post is missing or empty.")

        # Tone is reviewed by a human, not failed by keyword matching.
        platform_passed = all(checks.values())

        evaluation_results[platform] = {
            "character_count": len(post) if isinstance(post, str) else 0,
            "checks": checks,
            "passed": platform_passed,
            "tone_review": "MANUAL REVIEW REQUIRED",
            "warnings": warnings,
            "issues": issues
        }

    overall_passed = all(
        result["passed"]
        for result in evaluation_results.values()
    )

    evaluation = {
        "brand": brand.get("brand_name", "Unknown"),
        "overall_passed": overall_passed,
        "platform_results": evaluation_results
    }

    print("\nCONTENT EVALUATION")
    print("------------------")

    for platform, result in evaluation_results.items():

        status = "PASS" if result["passed"] else "NEEDS REVIEW"

        print(f"\n{platform.upper()}: {status}")
        print(f"Character count: {result['character_count']}")

        for check_name, passed in result["checks"].items():
            print(
                f"{check_name}: "
                f"{'PASS' if passed else 'FAIL'}"
            )

        print("Tone: MANUAL REVIEW REQUIRED")

        for issue in result["issues"]:
            print("Issue:", issue)

    print(
        "\nOverall evaluation: "
        + ("PASS" if overall_passed else "NEEDS REVIEW")
    )

    return evaluation



def improve_weak_posts(posts, brand, ai_evaluation):
    """Rewrite only posts with a brand voice score below 7/10."""

    print("\nChecking posts for automatic improvement...")

    weak_platforms = []

    platform_reviews = ai_evaluation.get("platform_reviews", {})

    for platform in ["linkedin", "x", "instagram"]:

        review = platform_reviews.get(platform, {})
        scores = review.get("scores", {})

        if not scores:
            continue

        valid_scores = [
            score for score in scores.values()
            if isinstance(score, (int, float))
        ]

        if not valid_scores:
            continue

        average_score = sum(valid_scores) / len(valid_scores)

        print(f"{platform.upper()} score: {average_score:.1f}/10")

        if average_score < 7:
            weak_platforms.append(platform)

    if not weak_platforms:
        print("All posts meet the brand voice score target.")
        return posts

    print("\nWeak posts found:", ", ".join(weak_platforms))
    print("Automatically improving weak posts...")

    examples_path = BASE_DIR / "brand_examples.json"

    with open(examples_path, "r", encoding="utf-8") as file:
        examples_data = json.load(file)

    examples = examples_data.get("examples", [])

    groq_client = Groq(
        api_key=os.getenv("GROQ_API_KEY")
    )

    groq_model = os.getenv(
        "GROQ_MODEL",
        "openai/gpt-oss-20b"
    )

    improvement_prompt = f"""
You are a professional social media copywriter for Khadejah Collection.

Your task is to improve only the weak social media posts.

BRAND INFORMATION:
{json.dumps(brand, ensure_ascii=False, indent=2)}

AUTHENTIC BRAND CAPTIONS:
{json.dumps(examples, ensure_ascii=False, indent=2)}

ORIGINAL POSTS:
{json.dumps(posts, ensure_ascii=False, indent=2)}

EVALUATION FEEDBACK:
{json.dumps(platform_reviews, ensure_ascii=False, indent=2)}

PLATFORMS THAT MUST BE IMPROVED:
{json.dumps(weak_platforms)}

IMPORTANT RULES:

1. Rewrite only the platforms listed for improvement.
2. Keep all other platform posts exactly unchanged.
3. Learn the elegant, sophisticated and welcoming writing style
   from the authentic captions.
4. Use attractive collection headlines where appropriate.
5. Use graceful openings and short, readable paragraphs.
6. Use premium language naturally, without overusing adjectives.
7. Adapt the style to each platform. Do not make LinkedIn or X
   look like Instagram captions.
8. Preserve the original content idea.
9. Do not invent products, fabrics, discounts, prices, availability,
   product features or collection details.
10. Khadejah Collection is a retailer. Do not falsely claim that
    it manufactures or designs the products.
11. Include an approved call to action.
12. Avoid all words listed in brand words_to_avoid.
13. LinkedIn must stay within 3000 characters.
14. X must stay below 280 characters.
15. Instagram must stay within 2200 characters.

Return only a valid JSON object containing exactly these fields:
linkedin, x, instagram.

Do not include Markdown or explanations.
"""

    try:
        response = groq_client.chat.completions.create(
            model=groq_model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You improve social media posts while preserving "
                        "brand identity. Return valid JSON only."
                    )
                },
                {
                    "role": "user",
                    "content": improvement_prompt
                }
            ],
            response_format={"type": "json_object"},
            temperature=0.5,
            max_completion_tokens=5000
        )

        response_text = response.choices[0].message.content

        if not response_text:
            raise ValueError("Groq returned an empty improvement response.")

        improved_posts = json.loads(response_text)

        for platform in ["linkedin", "x", "instagram"]:
            if (
                platform not in improved_posts
                or not isinstance(improved_posts[platform], str)
            ):
                raise ValueError(
                    f"Improved response has an invalid {platform} post."
                )

        for platform in ["linkedin", "x", "instagram"]:
            if platform not in weak_platforms:
                improved_posts[platform] = posts[platform]

        print("Weak posts successfully improved.")

        return improved_posts

    except Exception as error:
        print("\nAutomatic improvement could not be completed.")
        print("Keeping the original posts.")
        print("Reason:", error)

        return posts




def evaluate_brand_voice(posts, brand):
    """Use Groq AI to evaluate brand voice and writing quality."""

    print("\nEvaluating brand voice using Groq AI...")

    groq_client = Groq(
        api_key=os.getenv("GROQ_API_KEY")
    )

    groq_model = os.getenv(
        "GROQ_MODEL",
        "openai/gpt-oss-20b"
    )

    brand_details = {
        "brand_name": brand.get("brand_name", "Khadejah Collection"),
        "personality": brand.get("brand_personality", []),
        "tone": brand.get("tone", []),
        "target_audience": brand.get("target_audience", ""),
        "products": brand.get("products", [])
    }
    examples_path = BASE_DIR / "brand_examples.json"

    with open(examples_path, "r", encoding="utf-8") as file:
        brand_examples = json.load(file).get("examples", [])

    prompt = f"""
Evaluate these three social media posts for brand quality.

BRAND INFORMATION:
{json.dumps(brand_details, ensure_ascii=False, indent=2)}

AUTHENTIC BRAND CAPTION EXAMPLES:
{json.dumps(brand_examples, ensure_ascii=False, indent=2)}

SOCIAL MEDIA POSTS:
{json.dumps(posts, ensure_ascii=False, indent=2)}

Evaluate each platform on a scale from 1 to 10 for:
- elegance
- trustworthiness
- welcoming_tone
- professionalism
- product_relevance
- natural_writing
- style_similarity

Also provide:
- overall_score (1 to 10)
- strengths (a list of positive observations)
- improvements (a list of specific suggestions)

Be fair and honest. Do not give high scores automatically.
Do not invent product features, discounts or claims.

Return only valid JSON in this structure:
{{
    "overall_score": 8,
    "platform_reviews": {{
        "linkedin": {{
            "scores": {{
                "elegance": 8,
                "trustworthiness": 8,
                "welcoming_tone": 8,
                "professionalism": 8,
                "product_relevance": 8,
                "natural_writing": 8
            }},
            "strengths": [],
            "improvements": []
        }},
        "x": {{
            "scores": {{
                "elegance": 8,
                "trustworthiness": 8,
                "welcoming_tone": 8,
                "professionalism": 8,
                "product_relevance": 8,
                "natural_writing": 8
            }},
            "strengths": [],
            "improvements": []
        }},
        "instagram": {{
            "scores": {{
                "elegance": 8,
                "trustworthiness": 8,
                "welcoming_tone": 8,
                "professionalism": 8,
                "product_relevance": 8,
                "natural_writing": 8
            }},
            "strengths": [],
            "improvements": []
        }}
    }}
}}
"""

    response = groq_client.chat.completions.create(
        model=groq_model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an expert brand voice evaluator. "
                    "Evaluate content carefully and return valid JSON only."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
        max_completion_tokens=3000
    )

    response_text = response.choices[0].message.content

    if not response_text:
        raise ValueError("Groq returned an empty evaluation.")

    ai_evaluation = json.loads(response_text)

    if "overall_score" not in ai_evaluation:
        raise ValueError("AI evaluation is missing overall_score.")

    if "platform_reviews" not in ai_evaluation:
        raise ValueError("AI evaluation is missing platform_reviews.")

    print("\nAI brand voice evaluation completed.")
    print("Overall brand quality score:",
          ai_evaluation["overall_score"], "/ 10")

    return ai_evaluation

# --------------------------------------------------
# 6. SAVE JSON FILES
# --------------------------------------------------


def save_json(filename, data):

    file_path = BASE_DIR / filename

    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)


# --------------------------------------------------
# 6. CREATE APPROVAL EMAIL
# --------------------------------------------------


def send_approval_email(posts, idea, token, image_path=None):

    approve_url = (
        f"http://127.0.0.1:8765/approve?token={token}"
    )

    reject_url = (
        f"http://127.0.0.1:8765/reject?token={token}"
    )

    subject = "[Khadejah Collection] Approval required"

    plain_text = f"""
Khadejah Collection - Social Media Approval

Content idea:
{idea}

LINKEDIN:
{posts['linkedin']}

X:
{posts['x']}

INSTAGRAM:
{posts['instagram']}

Campaign image:
{"Attached to this email." if image_path else "Image generation was unsuccessful."}

Approve:
{approve_url}

Reject:
{reject_url}

Open these links on the same computer where the Python program is running.
"""

    linkedin_html = html.escape(posts["linkedin"]).replace("\n", "<br>")
    x_html = html.escape(posts["x"]).replace("\n", "<br>")
    instagram_html = html.escape(posts["instagram"]).replace("\n", "<br>")
    idea_html = html.escape(idea)

    image_message = (
        "<p><b>Campaign image:</b> See the attached image.</p>"
        if image_path else
        "<p><b>Campaign image:</b> Image generation was unsuccessful.</p>"
    )

    html_content = f"""
    <html>
    <body style="font-family: Arial, sans-serif; line-height: 1.6;">

        <h2>Khadejah Collection</h2>
        <h3>Social Media Content Approval</h3>

        <p><b>Content idea:</b> {idea_html}</p>

        <hr>

        <h3>LinkedIn Post</h3>
        <p>{linkedin_html}</p>

        <h3>X Post</h3>
        <p>{x_html}</p>

        <h3>Instagram Post</h3>
        <p>{instagram_html}</p>

        <hr>

        {image_message}

        <h3>Please review these posts and the campaign image</h3>

        <p>
            <a href="{approve_url}"
               style="background-color: #198754; color: white;
               padding: 12px 20px; text-decoration: none;
               border-radius: 5px;">
               APPROVE POSTS
            </a>
        </p>

        <p>
            <a href="{reject_url}"
               style="background-color: #dc3545; color: white;
               padding: 12px 20px; text-decoration: none;
               border-radius: 5px;">
               REJECT POSTS
            </a>
        </p>

        <p>
            Open these links on the same computer where the
            Python program is running.
        </p>

    </body>
    </html>
    """

    message = EmailMessage()

    message["Subject"] = subject
    message["From"] = SMTP_EMAIL
    message["To"] = APPROVAL_EMAIL

    message.set_content(plain_text)
    message.add_alternative(html_content, subtype="html")

    # Attach the campaign image when available.
    if image_path and Path(image_path).is_file():

        with open(image_path, "rb") as image_file:
         image_bytes = image_file.read()

      # Detect the actual image format automatically.
        import mimetypes

        mime_type, _ = mimetypes.guess_type(str(image_path))

        if mime_type and mime_type.startswith("image/"):
         maintype, subtype = mime_type.split("/", 1)
    else:
      maintype, subtype = "application", "octet-stream"

    message.add_attachment(
    image_bytes,
    maintype=maintype,
    subtype=subtype,
    filename=Path(image_path).name
            )

    print("Campaign image attached to approval email.")

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:

        server.login(
            SMTP_EMAIL,
            SMTP_APP_PASSWORD.replace(" ", "")
        )

        server.send_message(message)

    print("\nApproval email sent successfully!")


# --------------------------------------------------
# 7. WAIT FOR HUMAN APPROVAL
# --------------------------------------------------


def request_human_approval(posts, idea, image_path=None):

    token = secrets.token_urlsafe(24)
    approval_result = {"decision": None}
    class ApprovalHandler(BaseHTTPRequestHandler):

         def do_GET(self):

            parsed_url = urlparse(self.path)
            query = parse_qs(parsed_url.query)

            received_token = query.get("token", [""])[0]

            if received_token != token:
                status_code = 403
                response = "<h2>Invalid approval link.</h2>"

            elif approval_result["decision"] is not None:
                status_code = 409
                response = "<h2>A decision has already been recorded.</h2>"

            elif parsed_url.path == "/approve":
                decision = "approved"
                approval_result["decision"] = decision
                status_code = 200
                response = """
                <html>
                <body style="font-family: Arial; padding: 30px;">
                    <h2>Posts Approved!</h2>
                    <p>Your decision has been recorded successfully.</p>
                    <p>You can return to your VS Code terminal.</p>
                </body>
                </html>
                """

            elif parsed_url.path == "/reject":
                decision = "rejected"
                approval_result["decision"] = decision
                status_code = 200
                response = """
                <html>
                <body style="font-family: Arial; padding: 30px;">
                    <h2>Posts Rejected!</h2>
                    <p>Your decision has been recorded successfully.</p>
                    <p>You can return to your VS Code terminal.</p>
                </body>
                </html>
                """

            else:
                status_code = 404
                response = "<h2>Page not found.</h2>"

            response_bytes = response.encode("utf-8")

            self.send_response(status_code)
            self.send_header(
                "Content-Type",
                "text/html; charset=utf-8"
            )
            self.send_header(
                "Content-Length",
                str(len(response_bytes))
            )
            self.send_header("Connection", "close")
            self.end_headers()

            self.wfile.write(response_bytes)
            self.wfile.flush()

            self.close_connection = True

    def log_message(self, format, *args):
            pass

    server = HTTPServer(("127.0.0.1", 8765), ApprovalHandler)

    # Run the approval server in a background thread.
    server.timeout = 1

    import threading

    server_thread = threading.Thread(
        target=server.serve_forever,
        daemon=True
    )

    try:

        server_thread.start()

        print("\nApproval server started successfully.")
        print("Sending approval email...")

        send_approval_email(posts, idea, token, image_path)

        print("\nWaiting for your decision...")
        print("Open Gmail on this same computer.")
        print("Click Approve or Reject.")
        print("Waiting for up to 15 minutes.")

        start_time = time.monotonic()
        timeout_seconds = 15 * 60

        while (
            approval_result["decision"] is None
            and time.monotonic() - start_time < timeout_seconds
        ):
            time.sleep(0.5)

    finally:

        server.shutdown()
        server.server_close()
        server_thread.join(timeout=2)

    decision = approval_result["decision"]

    if decision is None:
        decision = "expired"

    approval_data = {
        "brand": "Khadejah Collection",
        "idea": idea,
        "status": decision,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

    save_json("approval.json", approval_data)

    return decision



# --------------------------------------------------
# 8. MAIN PROGRAM
# --------------------------------------------------



def generate_campaign_image(idea, brand):
    print("\nGenerating your fashion campaign image using Pollinations...")

     
    
    image_prompt = f"""
 Create a premium luxury fashion advertising photograph
 for Khadejah Collection, a Pakistani women's traditional
 clothing retailer.

 CAMPAIGN IDEA:
 {idea}

 ART DIRECTION:
 Luxury Pakistani fashion editorial photography.
 Sophisticated, graceful, elegant and timeless.
 Inspired by premium Eastern fashion catalogues.

 MAIN SUBJECT:
 A beautifully presented Pakistani embroidered
 three-piece shalwar kameez suit.

 CLOTHING DETAILS:
 - Delicate and intricate traditional embroidery.
 - Beautiful embroidered neckline and sleeves.
 - Elegant matching trousers.
 - A flowing dupatta with detailed borders.
 - Rich, realistic fabric texture.
 - Authentic Pakistani clothing design.

 COLOUR PALETTE:
 Soft ivory, champagne, dusty rose, pastel pink,
 sage green and muted gold.
 Choose colours that complement the campaign idea.

 COMPOSITION:
 Create a luxurious product-only flat-lay photograph.
 Display the complete three-piece Pakistani outfit
  beautifully arranged on a premium neutral surface.
 Show the embroidered neckline, sleeves, trousers
 and dupatta clearly.
 No human model. No mannequin. No person.
 The clothing must be the only main subject.

 BACKGROUND:
  Minimal luxury studio setting.
 Warm cream or beige background.
 Soft natural daylight and subtle shadows.
 Premium editorial product photography.

 IMAGE QUALITY:
 Photorealistic commercial fashion photography.
 Sharp embroidery and realistic fabric details.
 Professional lighting and balanced composition.
 High-end clothing catalogue quality.

  IMPORTANT:
 The clothing must look authentically Pakistani.
 Do not create Western dresses.
 Do not copy an existing designer's exact outfit.
 Do not add logos, text or watermarks.
 Avoid distorted human faces and hands.
 Do not make the clothing look artificial or plastic.
 """



    
    try:
        encoded_prompt = urllib.parse.quote(image_prompt, safe="")

        # Generate a different seed for every image request.
        image_seed = secrets.randbelow(1000000000)

        image_url = (
            "https://image.pollinations.ai/prompt/"
            f"{encoded_prompt}"
            f"?width=768&height=768"
            f"&seed={image_seed}"
            f"&nologo=true"
        )

        print(f"Image generation seed: {image_seed}")


        request = urllib.request.Request(
            image_url,
            headers={"User-Agent": "KhadejahCollectionAgent/1.0"}
        )

        with urllib.request.urlopen(request, timeout=180) as response:
            content_type = response.headers.get("Content-Type", "")

            if not content_type.startswith("image/"):
                raise ValueError(
                    f"Expected an image but received: {content_type}"
                )

            image_bytes = response.read()

        if not image_bytes:
            raise ValueError("The image response was empty.")

                # Create a unique filename for this campaign image.
        image_filename = (
            f"khadejah_campaign_{time.strftime('%Y%m%d_%H%M%S')}"
            f"_{image_seed}.jpg"
        )

        # Keep the image temporarily outside generated_images.
        image_path = BASE_DIR / f".pending_{image_filename}"

        with open(image_path, "wb") as image_file:
            image_file.write(image_bytes)

        print("\nCampaign image generated successfully!")
        print("Image is temporarily prepared for human approval.")

        return image_path

    except Exception as error:
        print("\nImage generation could not be completed.")
        print(f"Reason: {error}")
        print("Your approved social media posts are still saved.")

        return None



def main():

    print("AI Social Media Agent")
    print("---------------------")

    brand = load_brand_brief()

    print(f"Brand: {brand['brand_name']}")

    
    idea_input = input(
        "\nEnter your content idea or website URL: "
    ).strip()

    if not idea_input:
        raise ValueError("Content idea or website URL cannot be empty.")

    # Check whether the user entered a website URL.
    parsed_input = urlparse(idea_input)

    if parsed_input.scheme in ("http", "https") and parsed_input.netloc:

        website_content = extract_website_content(idea_input)

        idea = f"""
        Create a social media campaign using the following website as the source.

        SOURCE WEBSITE:
        {idea_input}

        EXTRACTED WEBSITE CONTENT:
        {website_content}

        Use only relevant and supported information from this webpage.
        Do not invent product details, prices, discounts or claims.
        """

    else:
        # Keep the existing text-idea functionality.
        idea = idea_input


    print("\nGenerating social media posts...")

    # Step 1: Generate social media posts.
    posts = generate_posts(idea, brand)

    
    # Step 2: Evaluate the original posts using AI.
    original_posts = posts.copy()

    ai_evaluation = evaluate_brand_voice(posts, brand)

    # Step 3: Automatically improve weak posts.
    posts = improve_weak_posts(
        posts,
        brand,
        ai_evaluation
    )

    # Step 4: Re-evaluate if any posts were improved.
    if posts != original_posts:
        print("\nVerifying improved posts...")
        ai_evaluation = evaluate_brand_voice(posts, brand)

    # Run rule-based checks on the final posts.
    evaluation = evaluate_posts(posts, brand)

    # Combine both evaluation results.
    evaluation["ai_brand_voice"] = ai_evaluation

    # Save the final evaluation and drafts.
    save_json("evaluation.json", evaluation)
    save_json("posts.json", posts)


    print("\nLINKEDIN POST")
    print(posts["linkedin"])

    print("\nX POST")
    print(posts["x"])

    print("\nINSTAGRAM POST")
    print(posts["instagram"])

    print("\nDrafts saved in posts.json.")

    # Step 3: Generate the campaign image BEFORE approval.
    image_path = generate_campaign_image(idea, brand)

    if image_path:
        print("\nCampaign image is ready for approval.")
    else:
        print("\nNo campaign image was generated.")
        print("The posts can still be reviewed.")

    # Step 4: Send posts AND image to the human approver.
    decision = request_human_approval(
        posts,
        idea,
        image_path
    )

            # Step 5: Save content and image only after approval.
    if decision == "approved":

        save_json("approved_posts.json", posts)

        print("\nSUCCESS: Posts approved!")
        print("Approved posts saved in approved_posts.json.")

        if image_path and image_path.exists():

            image_folder = BASE_DIR / "generated_images"
            image_folder.mkdir(parents=True, exist_ok=True)

            approved_image_path = image_folder / image_path.name.replace(
                ".pending_", ""
            )

            image_path.replace(approved_image_path)

            print(f"Approved campaign image saved at: {approved_image_path}")

    elif decision == "rejected":

        print("\nPosts were rejected.")
        print("They will not proceed to the next stage.")

        if image_path and image_path.exists():
            image_path.unlink()
            print("Temporary campaign image deleted.")

    else:

        print("\nApproval timed out.")
        print("No posts were approved.")

        if image_path and image_path.exists():
            image_path.unlink()
            print("Temporary campaign image deleted.")

    print("\nApproval status saved in approval.json.")


if __name__ == "__main__":
    main()
