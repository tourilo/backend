import os
import json
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(base_url='https://api.gapgpt.app/v1', api_key=os.getenv("OPENAI_API_KEY"))

def ask_gpt(prompt, model="o3"):
    response = client.responses.create(
        model=model,
        input=f"{prompt}\n\nIMPORTANT: Return ONLY a valid JSON object with no extra text."
    )

    output_text = response.output_text.strip()

    try:
        return json.loads(output_text)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON from model: {output_text}") from e



def generate_destination_images(destination, n=5, size="1024x1024", style="cinematic, high detail, travel poster, vibrant colors"):
    """
    Sends a destination to the image model and returns 1 main image + 4 alternate images.
    Images are returned as base64-encoded PNG data.
    """
    prompt = f"Travel hero image of {destination} — {style}. Foreground and background depth, great lighting, no text."

    img_response = client.images.generate(
        model="gpt-image-1",
        prompt=prompt,
        n=n,
        size=size
    )

    # Convert to base64 strings
    images = [f"data:image/png;base64,{img.b64_json}" for img in img_response.data]

    return {
        "main": images[0],
        "others": images[1:5]  # first is main, next four are alternates
    }