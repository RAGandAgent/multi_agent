import os
from dotenv import load_dotenv 
from langchain_deepseek import ChatDeepSeek
from langgraph.prebuilt import create_react_agent
from langchain_core.tools import tool
from pydantic import BaseModel, Field
import json
import pymysql
from langchain_tavily import TavilySearch
import requests
from bs4 import BeautifulSoup
from urllib.parse import quote
from pathlib import Path

# 加载环境变量
load_dotenv(override=True)


# ✅ 创建Tavily搜索工具
search_tool = TavilySearch(max_results=5, topic="general")

# ✅ 创建谷歌搜索工具（不需要API KEY）
class GoogleSearchSchema(BaseModel):
    query: str = Field(description="搜索查询关键词")
    num_results: int = Field(default=5, description="返回结果数量，默认5个")

@tool(args_schema=GoogleSearchSchema) # 指定参数验证模型为上面定义的 GoogleSearchSchema
def google_search(query: str, num_results: int = 5) -> str:
    """
    使用谷歌搜索获取信息，不需要API KEY。
    适用于搜索最新信息、新闻、技术文档等。
    """
    try:
        # 构建搜索URL
        search_url = f"https://www.google.com/search?q={quote(query)}&num={num_results}"
        
        # 设置请求头模拟浏览器
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        response = requests.get(search_url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # 提取搜索结果
        results = []
        search_results = soup.find_all('div', class_='g')
        
        for i, result in enumerate(search_results[:num_results]):
            title_elem = result.find('h3')
            link_elem = result.find('a')
            snippet_elem = result.find('span', class_='aCOpRe')
            
            if title_elem and link_elem:
                title = title_elem.get_text()
                link = link_elem.get('href', '')
                snippet = snippet_elem.get_text() if snippet_elem else "无描述"
                
                results.append({
                    'title': title,
                    'link': link,
                    'snippet': snippet
                })
        
        if results:
            return json.dumps(results, ensure_ascii=False, indent=2)
        else:
            return "未找到相关搜索结果"
            
    except Exception as e:
        return f"搜索失败: {str(e)}"

# ✅ 创建网页内容抓取工具
class WebScrapingSchema(BaseModel):
    url: str = Field(description="要抓取的网页URL")
    extract_text: bool = Field(default=True, description="是否只提取文本内容")

@tool(args_schema=WebScrapingSchema)
def web_scraping(url: str, extract_text: bool = True) -> str:
    """
    抓取指定网页的内容。
    可以获取网页的文本内容或HTML源码。
    """
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        response.encoding = response.apparent_encoding
        
        if extract_text:
            soup = BeautifulSoup(response.text, 'html.parser')
            # 移除脚本和样式元素
            for script in soup(["script", "style"]):
                script.decompose()
            
            # 获取文本内容
            text = soup.get_text()
            # 清理文本
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = '\n'.join(chunk for chunk in chunks if chunk)
            
            # 限制返回内容长度
            if len(text) > 3000:
                text = text[:3000] + "\n\n[内容已截断...]"
            
            return text
        else:
            return response.text[:3000] + "\n\n[HTML内容已截断...]" if len(response.text) > 3000 else response.text
            
    except Exception as e:
         return f"网页抓取失败: {str(e)}"


SEARCH_TOOL=[
    search_tool,
    google_search,
    web_scraping
]