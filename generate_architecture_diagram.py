#!/usr/bin/env python3
"""
Generate architecture diagram for ArXiv Paper Pulse application using image generation.
Creates a prompt optimized for nano banana style (flat, high contrast, simple shapes).
"""

from arxiv_paper_pulse.image_generator import ImageGenerator
from pathlib import Path
from datetime import datetime

def create_architecture_prompt():
    """
    Create a detailed architecture prompt optimized for nano banana style.
    Nano banana works best with: flat style, high contrast, simple shapes, clear connectors.
    """
    prompt = """Create a minimal technical architecture diagram showing the ArXiv Paper Pulse application architecture. Use a flat style with high contrast, simple geometric shapes, and clear directional connectors. Avoid photorealistic backgrounds and dense embedded text.

The diagram should show:

TOP LAYER - User Interfaces:
- Web Frontend (HTML/JS) - left side
- REST API (FastAPI) - center
- CLI Interface - right side

MIDDLE LAYER - Core Processing Modules (arranged horizontally):
- ArxivSummarizer (core.py) - main summarization engine, connects to Gemini API
- DocumentProcessor (documents.py) - PDF processing, connects to File API
- ImageGenerator (image_generator.py) - image generation, connects to Gemini Image API
- PaperEmbeddings (embeddings.py) - semantic search, connects to Gemini Embeddings
- BatchProcessor (batch_processor.py) - async batch processing
- ChatSession (chat.py) - interactive conversations
- ArticleGenerator (article_generator.py) - article creation
- BeehiivReader (beehiiv_reader.py) - RSS feed integration

BOTTOM LAYER - External Services & Data Storage:
- Google Gemini API (large box on left) - with connections to: Generate Content, File API, Image Generation, Embeddings, Batch API, Context Caching
- arXiv API (box on right) - paper fetching
- Data Storage (box in center) - showing: summaries/, raw/, briefings/, images/, articles/, beehiiv/

CONNECTIONS:
- User Interfaces → Core Modules (downward arrows)
- Core Modules → External Services (downward arrows)
- ArxivSummarizer → Gemini API (thick connection)
- DocumentProcessor → File API (thick connection)
- ImageGenerator → Gemini Image API (thick connection)
- All modules → Data Storage (downward arrows)

STYLING:
- Use simple rectangles for components
- Use arrows for data flow
- Use different colors for different layers (e.g., blue for UI, green for core, orange for external)
- High contrast background (white or light gray)
- Minimal text labels (component names only)
- Clean, professional appearance suitable for technical documentation"""

    return prompt

def main():
    """Generate and save the architecture diagram."""
    print("Creating architecture diagram prompt...")
    prompt = create_architecture_prompt()

    print("Initializing ImageGenerator...")
    generator = ImageGenerator()

    # Create output filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_filename = f"architecture_diagram_{timestamp}.png"
    output_path = generator.output_dir / output_filename

    print(f"Generating architecture diagram...")
    print(f"Prompt length: {len(prompt)} characters")

    try:
        saved_path = generator.generate_and_save(prompt, str(output_path))
        print(f"✅ Architecture diagram generated successfully!")
        print(f"📁 Saved to: {saved_path}")
        print(f"\nPrompt used:")
        print("-" * 80)
        print(prompt[:500] + "..." if len(prompt) > 500 else prompt)
        print("-" * 80)
        return saved_path
    except Exception as e:
        print(f"❌ Error generating diagram: {e}")
        raise

if __name__ == "__main__":
    main()

