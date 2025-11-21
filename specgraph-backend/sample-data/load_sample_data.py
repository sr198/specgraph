"""
Sample Data Loader - Phase 1
Loads sample SDD specifications into the knowledge graph via API
"""

import asyncio
import httpx
import yaml
import re
from pathlib import Path
from typing import Dict, Any, List

# API configuration
API_BASE_URL = "http://localhost:3000/api/v1"
API_KEY = "dev-dev_key_1"  # Development API key


async def parse_markdown_file(file_path: Path) -> Dict[str, Any]:
    """Parse markdown file with frontmatter"""
    content = file_path.read_text()

    # Extract frontmatter
    frontmatter_match = re.match(r'^---\n(.*?)\n---\n(.*)$', content, re.DOTALL)

    if not frontmatter_match:
        raise ValueError(f"No frontmatter found in {file_path}")

    frontmatter_yaml = frontmatter_match.group(1)
    markdown_content = frontmatter_match.group(2).strip()

    # Parse frontmatter
    frontmatter = yaml.safe_load(frontmatter_yaml)

    return {
        "frontmatter": frontmatter,
        "content": markdown_content,
    }


async def create_node(client: httpx.AsyncClient, data: Dict[str, Any]) -> Dict[str, Any]:
    """Create a node via API"""
    frontmatter = data["frontmatter"]
    content = data["content"]

    payload = {
        "type": frontmatter["type"],
        "content": content,
        "status": frontmatter.get("status", "draft"),
        "version": frontmatter.get("version", "1.0.0"),
        "author": frontmatter.get("author", "system@specgraph.dev"),
        "metadata": frontmatter.get("metadata", {}),
        "relationships": [],
    }

    # Add references as relationships
    if "references" in frontmatter:
        for ref_id in frontmatter["references"]:
            payload["relationships"].append({
                "type": "REFERENCES",
                "target_id": ref_id,
                "reason": "Referenced in frontmatter",
            })

    response = await client.post(
        f"{API_BASE_URL}/nodes",
        json=payload,
        headers={"X-API-Key": API_KEY},
    )

    if response.status_code == 201:
        return response.json()
    else:
        print(f"Error creating node: {response.status_code}")
        print(response.text)
        raise Exception(f"Failed to create node: {response.status_code}")


async def load_all_sample_data():
    """Load all sample data files"""
    sample_dir = Path(__file__).parent

    # Get all markdown files
    files = sorted(sample_dir.glob("*.md"))

    print(f"Found {len(files)} sample data files")

    async with httpx.AsyncClient(timeout=30.0) as client:
        # Check API health
        try:
            health_response = await client.get(f"{API_BASE_URL}/health")
            if health_response.status_code != 200:
                print("API is not healthy!")
                return
            print("API is healthy")
        except Exception as e:
            print(f"Failed to connect to API: {e}")
            print("Make sure the API is running at http://localhost:3000")
            return

        # Load files in order
        created_nodes = []
        for file_path in files:
            print(f"\nLoading: {file_path.name}")

            try:
                data = await parse_markdown_file(file_path)
                node = await create_node(client, data)
                created_nodes.append(node)
                print(f"✓ Created node: {node['id']} (type: {node['type']})")
            except Exception as e:
                print(f"✗ Failed to load {file_path.name}: {e}")
                # Continue with other files

        print(f"\n{'='*60}")
        print(f"Summary: Created {len(created_nodes)} nodes")
        print(f"{'='*60}")

        for node in created_nodes:
            print(f"  • {node['id']} ({node['type']})")


if __name__ == "__main__":
    print("SpecGraph Sample Data Loader")
    print("="*60)

    asyncio.run(load_all_sample_data())