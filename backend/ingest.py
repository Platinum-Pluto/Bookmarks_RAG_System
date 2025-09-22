import requests as req
from bs4 import BeautifulSoup
import re
from pytubefix import YouTube
from pytubefix.cli import on_progress
import json
from langchain_core.documents import Document
from tqdm import tqdm
from concurrent.futures import ThreadPoolExecutor, TimeoutError
import uuid


filtered_data = {}

youtube_patterns = [
    r"youtube\.com/watch\?v=",
    r"youtu\.be/",
    r"/embed/"
]

def url_type(url: str) -> str:
    for pattern in youtube_patterns:
        if re.search(pattern, url):
            return "YT"
    if url.startswith("http://") or url.startswith("https://"):
        return "Valid"
    else:
        return "Invalid"

def yt_text(url: str) -> str:
    try:
        yt = YouTube(url, on_progress_callback=on_progress)
        caption = yt.captions.get('a.en')
        if not caption:
            return ""
        srt = caption.generate_srt_captions()
        lines = srt.split('\n')
        text_only = []
        for line in lines:
            if re.match(r'^\d+$', line):
                continue
            if re.match(r'\d{2}:\d{2}:\d{2},\d{3}', line):
                continue
            if line.strip() == '':
                continue
            text_only.append(line.strip())
        return "\n".join(text_only)
    except:
        return ""

def fetch_description(url: str) -> str:
    url_type_ = url_type(url)
    if url_type_ == "YT":
        return yt_text(url)
    elif url_type_ == "Valid":
        try:
            page = req.get(url, timeout=30)
            page.raise_for_status()
            soup = BeautifulSoup(page.content, 'html.parser')
            all_text = soup.get_text()
            return ' '.join(all_text.split())
        except:
            return ""
    else:
        return ""

def descriptions_extraction(url: str) -> str:
    """Run fetch_description with a 30-second timeout using ThreadPoolExecutor."""
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(fetch_description, url)
        try:
            description = future.result(timeout=30)  # max 30 seconds
        except:
            description = ""
    return description

def extract_from_children(children):
    global filtered_data
    for node in tqdm(children, desc="Processing children nodes", leave=False):
        if node.get("meta_info", {}).get("power_bookmark_meta") == "":
            bid = node.get("id", "")
            url = node.get("url", "")
            name = node.get("name", "")
            filtered_data[bid] = {
                "name": name,
                "url": url,
                "description": descriptions_extraction(url)
            }
        if "children" in node:
            extract_from_children(node["children"])

def update_json_bookmarks(input_file):
    global filtered_data
    if ".json" in input_file:
        with open(input_file, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = input_file

    roots = data.get("roots", {})
    for root_key in roots:
        root_obj = roots[root_key]
        if "children" in root_obj:
            extract_from_children(root_obj["children"])
    return filtered_data

def load_json(input_file):
    print("Starting load_json function")
    documents = []
    ids = []
    try:
        data = update_json_bookmarks(input_file)
        print(f"Data loaded and filtered. Number of items: {len(data)}")
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = {executor.submit(process_item, unique_id, info): (unique_id, info) for unique_id, info in data.items()}
            for future in tqdm(futures, desc="Processing URLs with threads"):
                unique_id, info = futures[future]
                try:
                    doc, doc_id = future.result()
                    documents.append(doc)
                    ids.append(doc_id)
                except Exception as exc:
                    print(f'{unique_id} generated an exception: {exc}')

        print(f"Finished processing URLs. Number of documents: {len(documents)}")
        return documents, ids
    except Exception as e:
        print(f"An error occurred in load_json: {e}")
        return [], []

def process_item(unique_id, info):
    doc_id = str(uuid.uuid4())  # generate new UUID
    content = f"Name: {info.get('name', '')}\nURL: {info.get('url', '')}\nDescription: {info.get('description', '')}"
    doc = Document(
        page_content=content,
        metadata={"name": info.get("name"), "url": info.get("url"), "source_id": str(unique_id)}  # keep original in metadata
    )
    return doc, doc_id
