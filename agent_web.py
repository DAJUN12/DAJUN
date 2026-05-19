import json
import requests
import streamlit as st
from openai import OpenAI

# ===== 页面全局设置 =====
st.set_page_config(
    page_title="小乐 AI 助手",
    page_icon="✨",
    layout="centered",
)

# ===== 自定义 CSS（圆角气泡、背景渐变、标题样式） =====
st.markdown("""
<style>
    /* 整体背景渐变 */
    .stApp {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
    }
    /* 标题居中且加大 */
    h1 {
        text-align: center;
        font-size: 3rem !important;
        color: #4a4a4a;
    }
    /* 聊天消息气泡 */
    .stChatMessage {
        border-radius: 20px;
        padding: 15px;
        margin: 10px 0;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05);
    }
</style>
""", unsafe_allow_html=True)

# ===== 标题和介绍 =====
st.title("✨ 小乐 AI 助手")
st.caption("你的专属智能伙伴，查天气、算数学、聊知识。")

# ===== 侧边栏菜单 =====
with st.sidebar:
    st.header("🌟 功能菜单")
    st.markdown("""
    - 🌤️ **天气查询**：输入“北京天气”
    - 🧮 **数学计算**：输入“(123+456)*78”
    - 📚 **知识搜索**：输入“什么是 Transformer”
    """)
    st.divider()
    st.caption("Powered by DeepSeek & Streamlit")

# ===== 初始化 DeepSeek 客户端 =====
client = OpenAI(
    api_key="sk-你的DeepSeek-Key",  # 替换为你的真实 Key
    base_url="https://api.deepseek.com"
)

# ===== 工具函数（保持不变） =====
def get_weather(city: str) -> str:
    try:
        url = f"https://wttr.in/{city}?format=4&m"
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            return f"{city}天气：{resp.text.strip()}"
        else:
            return f"未查到{city}的天气，请检查城市名。"
    except Exception as e:
        return f"天气查询失败：{str(e)}"

def calculate(expression: str) -> str:
    allowed = set("0123456789+-*/().% ")
    if not all(c in allowed for c in expression):
        return "错误：表达式包含不允许的字符。"
    try:
        return f"计算结果：{eval(expression)}"
    except Exception as e:
        return f"计算出错：{str(e)}"

BUILTIN_KNOWLEDGE = {
    "transformer": "Transformer 是 Google 在 2017 年提出的深度学习架构，基于自注意力机制，是现代大语言模型的基础。",
    "深度学习": "深度学习是机器学习的分支，使用多层神经网络自动提取特征。",
    "python": "Python 是一种高级编程语言，以简洁易读著称，广泛应用于 AI、数据分析等领域。",
    "rag": "RAG（检索增强生成）结合了检索与生成，让大模型能基于外部知识库回答，减少幻觉。",
    "lora": "LoRA 是一种高效的大模型微调方法，只训练少量参数，大幅降低显存需求。",
}

def search_knowledge(query: str) -> str:
    query_lower = query.lower()
    for keyword, explanation in BUILTIN_KNOWLEDGE.items():
        if keyword in query_lower:
            return f"关于 {keyword}：{explanation}"
    return f"关于“{query}”，知识库中暂无详细资料。可尝试询问：Transformer、深度学习、Python、RAG、LoRA。"

# ===== 工具描述（保持不变） =====
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询指定城市的实时天气。city 为城市名。",
            "parameters": {
                "type": "object",
                "properties": {"city": {"type": "string", "description": "城市名称"}},
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "执行数学计算。expression 为数学表达式。",
            "parameters": {
                "type": "object",
                "properties": {"expression": {"type": "string", "description": "数学表达式"}},
                "required": ["expression"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_knowledge",
            "description": "搜索技术知识库，查询编程/AI概念。",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string", "description": "搜索关键词"}},
                "required": ["query"]
            }
        }
    }
]

available_functions = {
    "get_weather": get_weather,
    "calculate": calculate,
    "search_knowledge": search_knowledge,
}

# ===== 初始化聊天记录 =====
if "messages" not in st.session_state:
    st.session_state.messages = []

# ===== 显示历史聊天记录 =====
for msg in st.session_state.messages:
    if msg["role"] == "user":
        with st.chat_message("user", avatar="👤"):
            st.markdown(msg["content"])
    else:
        with st.chat_message("assistant", avatar="✨"):
            st.markdown(msg["content"])

# ===== 处理用户输入 =====
if prompt := st.chat_input("试试问我天气、数学题、AI 知识..."):
    # 保存并显示用户消息
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="👤"):
        st.markdown(prompt)

    # 调用 Agent 生成回复
    with st.chat_message("assistant", avatar="✨"):
        message_placeholder = st.empty()
        message_placeholder.markdown("思考中...")

        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": prompt}],
            tools=tools,
            tool_choice="auto"
        )
        response_message = response.choices[0].message

        if response_message.tool_calls:
            tool_results = []
            for tool_call in response_message.tool_calls:
                func_name = tool_call.function.name
                func_args = json.loads(tool_call.function.arguments)
                result = available_functions[func_name](**func_args)
                tool_results.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result
                })
            messages = [{"role": "user", "content": prompt}] + [response_message] + tool_results
            final_response = client.chat.completions.create(
                model="deepseek-chat",
                messages=messages
            )
            answer = final_response.choices[0].message.content
        else:
            answer = response_message.content

        message_placeholder.markdown(answer)

    # 保存 AI 回复
    st.session_state.messages.append({"role": "assistant", "content": answer})