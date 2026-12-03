import os
import requests
from datetime import datetime
from fastmcp import FastMCP

mcp = FastMCP("Video Comments Analyzer")

VK_TOKEN = os.environ.get("VK_TOKEN", "")

@mcp.tool()
def get_vk_comments(owner_id: int, video_id: int, count: int = 100) -> dict:
    """Получить комментарии к видео VK. owner_id со знаком минус для сообществ."""
    if not VK_TOKEN:
        return {"error": "VK_TOKEN не установлен"}
    
    url = "https://api.vk.com/method/video.getComments"
    params = {
        "v": "5.199",
        "owner_id": owner_id,
        "video_id": video_id,
        "count": min(count, 200),
        "extended": 1,
        "need_likes": 1,
        "access_token": VK_TOKEN
    }
    response = requests.get(url, params=params, timeout=15)
    data = response.json()
    
    if "error" in data:
        return {"error": data["error"]}
    
    profiles = {p["id"]: f"{p['first_name']} {p['last_name']}" 
                for p in data.get("response", {}).get("profiles", [])}
    
    comments = []
    for item in data["response"].get("items", []):
        comments.append({
            "id": item["id"],
            "author_id": item["from_id"],
            "author_name": profiles.get(item["from_id"], "Неизвестно"),
            "text": item.get("text", ""),
            "date": datetime.fromtimestamp(item["date"]).strftime("%Y-%m-%d %H:%M"),
            "likes": item["likes"]["count"],
            "reply_to": item.get("reply_to_comment"),
            "reply_to_user": item.get("reply_to_user")
        })
    
    return {
        "total": data["response"]["count"],
        "returned": len(comments),
        "comments": comments
    }

@mcp.tool()
def get_rutube_comments(video_id: str, limit: int = 100) -> dict:
    """Получить комментарии к видео Rutube. video_id из URL видео."""
    url = f"https://rutube.ru/api/comments/video/{video_id}/"
    params = {"limit": min(limit, 100)}
    response = requests.get(url, params=params, timeout=15)
    data = response.json()
    
    comments = []
    for item in data.get("results", []):
        comments.append({
            "id": item["id"],
            "author_id": item["user"]["id"],
            "author_name": item["user"]["name"],
            "text": item.get("text", ""),
            "date": item["created_ts"],
            "likes": item["likes_number"],
            "dislikes": item["dislikes_number"],
            "replies": item["replies_number"],
            "is_pinned": item["is_pinned"]
        })
    
    return {
        "total": data.get("comments_count", 0),
        "has_next": data.get("has_next", False),
        "returned": len(comments),
        "comments": comments
    }

@mcp.tool()
def filter_by_author(comments: list, author_name: str) -> list:
    """Отфильтровать комментарии по имени автора (частичное совпадение, без учёта регистра)."""
    if not isinstance(comments, list):
        return []
    return [c for c in comments if author_name.lower() in c.get("author_name", "").lower()]

@mcp.tool()
def analyze_comments(comments: list, task: str) -> str:
    """Подготовить комментарии для анализа. task — описание задачи на русском."""
    if not isinstance(comments, list):
        return "Ожидается список комментариев"
    return f"Комментариев: {len(comments)}. Задача: {task}\n\nДанные:\n{comments[:100]}"
    
    app = mcp.streamable_http_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    mcp.run(transport="streamable-http", host="0.0.0.0", port=port)