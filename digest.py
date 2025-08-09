from langchain_core.documents import Document
import os
import json

input_file = "Bookmarks.json"
output_file = "bookmarkers.json"

filtered_data = {}
existing_entries = []

def extract_from_children(children):
    global filtered_data
    global existing_entries
    for node in children:
        if node.get("meta_info", {}).get("power_bookmark_meta") == "":
            bid = node.get("id", "")
            url = node.get("url", "")
            name = node.get("name", "")
            if bid not in existing_entries:
                filtered_data[bid] = {"name": name, "url": url}
                existing_entries.append(bid)
        if "children" in node:
            extract_from_children(node["children"], existing_entries, filtered_data)

def update_json_bookmarks():
    global filtered_data
    global existing_entries
    if os.path.exists(output_file):
        with open(output_file, "r", encoding="utf-8") as f:
            file = json.load(f)
    else:
        file = {}
    existing_entries = [bid for bid, info in file.items()]
    with open(input_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    roots = data.get("roots", {})
    for root_key in roots:
        root_obj = roots[root_key]
        if "children" in root_obj:
            extract_from_children(root_obj["children"])
    file.update(filtered_data)
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(file, f, indent=4, ensure_ascii=False)

    return filtered_data

def load_json():
    documents = []
    ids = []
    data = update_json_bookmarks()
    for unique_id, info in data.items():
        content = f"Name: {info.get('name', '')}\nURL: {info.get('url', '')}"
        doc = Document(page_content=content, metadata={"name": info.get("name"), "url": info.get("url"),"source_id": unique_id})
        documents.append(doc)
        ids.append(unique_id)
    
    return documents, ids

