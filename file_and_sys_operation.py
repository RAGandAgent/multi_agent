import os
from dotenv import load_dotenv 
from langchain_core.tools import tool
from pydantic import BaseModel, Field
import json
import pandas as pd
import subprocess
import platform
import psutil
import datetime
from pathlib import Path

# 加载环境变量
load_dotenv(override=True)

# ✅ 创建文件操作工具
class FileOperationSchema(BaseModel):
    operation: str = Field(description="操作类型: read, write, append, list, delete, exists")
    file_path: str = Field(description="文件路径")
    content: str = Field(default="", description="写入的内容（仅用于write和append操作）")

@tool(args_schema=FileOperationSchema)
def file_operations(operation: str, file_path: str, content: str = "") -> str:
    """
    执行文件操作，包括读取、写入、追加、列出目录、删除文件、检查文件是否存在。
    支持的操作类型：read, write, append, list, delete, exists
    """
    try:
        path = Path(file_path)
        
        if operation == "read":
            if path.exists() and path.is_file():
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    if len(content) > 2000:
                        content = content[:2000] + "\n\n[文件内容已截断...]"
                    return content
            else:
                return f"文件不存在: {file_path}"
                
        elif operation == "write":
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            return f"✅ 文件已写入: {file_path}"
            
        elif operation == "append":
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, 'a', encoding='utf-8') as f:
                f.write(content)
            return f"✅ 内容已追加到文件: {file_path}"
            
        elif operation == "list":
            if path.exists() and path.is_dir():
                items = []
                for item in path.iterdir():
                    item_type = "目录" if item.is_dir() else "文件"
                    size = item.stat().st_size if item.is_file() else "-"
                    items.append(f"{item_type}: {item.name} ({size} bytes)")
                return "\n".join(items[:50])  # 限制显示50个项目
            else:
                return f"目录不存在: {file_path}"
                
        elif operation == "delete":
            if path.exists():
                if path.is_file():
                    path.unlink()
                    return f"✅ 文件已删除: {file_path}"
                else:
                    return f"❌ 无法删除目录，请使用专门的目录删除工具"
            else:
                return f"文件不存在: {file_path}"
                
        elif operation == "exists":
            return f"文件存在: {path.exists()}"
            
        else:
            return f"不支持的操作类型: {operation}"
            
    except Exception as e:
        return f"文件操作失败: {str(e)}"

# ✅ 创建系统信息工具
@tool
def get_system_info() -> str:
    """
    获取当前系统的基本信息，包括操作系统、CPU、内存、磁盘使用情况等。
    """
    try:
        info = {
            "操作系统": platform.system(),
            "系统版本": platform.release(),
            "处理器": platform.processor(),
            "CPU核心数": psutil.cpu_count(logical=False),
            "逻辑CPU数": psutil.cpu_count(logical=True),
            "CPU使用率": f"{psutil.cpu_percent(interval=1):.1f}%",
            "内存总量": f"{psutil.virtual_memory().total / (1024**3):.1f} GB",
            "内存使用率": f"{psutil.virtual_memory().percent:.1f}%",
            "磁盘使用率": f"{psutil.disk_usage('/').percent:.1f}%",
            "当前时间": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        return json.dumps(info, ensure_ascii=False, indent=2)
        
    except Exception as e:
        return f"获取系统信息失败: {str(e)}"

# ✅ 创建命令执行工具
class CommandSchema(BaseModel):
    command: str = Field(description="要执行的命令")
    timeout: int = Field(default=30, description="超时时间（秒）")

@tool(args_schema=CommandSchema)
def execute_command(command: str, timeout: int = 30) -> str:
    """
    执行系统命令并返回结果。
    注意：仅执行安全的命令，避免执行可能损害系统的命令。
    """
    try:
        # 安全检查：禁止执行危险命令
        dangerous_commands = ['rm -rf', 'del', 'format', 'fdisk', 'mkfs', 'dd if=', 'shutdown', 'reboot']
        if any(dangerous in command.lower() for dangerous in dangerous_commands):
            return "❌ 拒绝执行潜在危险命令"
        
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        
        output = result.stdout if result.stdout else result.stderr
        if len(output) > 2000:
            output = output[:2000] + "\n\n[输出已截断...]"
            
        return f"命令执行结果 (返回码: {result.returncode}):\n{output}"
        
    except subprocess.TimeoutExpired:
        return f"❌ 命令执行超时 ({timeout}秒)"
    except Exception as e:
        return f"❌ 命令执行失败: {str(e)}"

# ✅ 创建时间和日期工具
class DateTimeSchema(BaseModel):
    operation: str = Field(description="操作类型: now, format, calculate, timezone")
    date_string: str = Field(default="", description="日期字符串（用于格式化或计算）")
    format_string: str = Field(default="%Y-%m-%d %H:%M:%S", description="日期格式")
    days_offset: int = Field(default=0, description="天数偏移量（用于日期计算）")

@tool(args_schema=DateTimeSchema)
def datetime_operations(operation: str, date_string: str = "", format_string: str = "%Y-%m-%d %H:%M:%S", days_offset: int = 0) -> str:
    """
    执行日期时间相关操作，包括获取当前时间、格式化日期、日期计算等。
    """
    try:
        if operation == "now":
            return datetime.datetime.now().strftime(format_string)
            
        elif operation == "format":
            if date_string:
                # 尝试解析日期字符串
                dt = datetime.datetime.fromisoformat(date_string.replace('Z', '+00:00'))
                return dt.strftime(format_string)
            else:
                return "请提供要格式化的日期字符串"
                
        elif operation == "calculate":
            base_date = datetime.datetime.now()
            if date_string:
                base_date = datetime.datetime.fromisoformat(date_string.replace('Z', '+00:00'))
            
            new_date = base_date + datetime.timedelta(days=days_offset)
            return new_date.strftime(format_string)
            
        elif operation == "timezone":
            import time
            return f"当前时区: {time.tzname[0]}, UTC偏移: {time.timezone // 3600} 小时"
            
        else:
            return f"不支持的操作类型: {operation}"
            
    except Exception as e:
        return f"日期时间操作失败: {str(e)}"

# ✅ 创建CSV数据处理工具
class CSVOperationSchema(BaseModel):
    operation: str = Field(description="操作类型: read, write, analyze")
    file_path: str = Field(description="CSV文件路径")
    data: str = Field(default="", description="CSV数据（JSON格式，用于写入操作）")

@tool(args_schema=CSVOperationSchema)
def csv_operations(operation: str, file_path: str, data: str = "") -> str:
    """
    执行CSV文件操作，包括读取、写入、基本分析。
    """
    try:
        if operation == "read":
            df = pd.read_csv(file_path)
            # 限制显示行数
            if len(df) > 10:
                preview = df.head(10)
                return f"CSV文件预览（前10行）：\n{preview.to_string()}\n\n总行数: {len(df)}, 总列数: {len(df.columns)}"
            else:
                return f"CSV文件内容：\n{df.to_string()}"
                
        elif operation == "write":
            if data:
                import json
                json_data = json.loads(data)
                df = pd.DataFrame(json_data)
                df.to_csv(file_path, index=False)
                return f"✅ 数据已写入CSV文件: {file_path}"
            else:
                return "请提供要写入的数据（JSON格式）"
                
        elif operation == "analyze":
            df = pd.read_csv(file_path)
            analysis = {
                "行数": len(df),
                "列数": len(df.columns),
                "列名": list(df.columns),
                "数据类型": df.dtypes.to_dict(),
                "缺失值": df.isnull().sum().to_dict(),
                "数值列统计": df.describe().to_dict() if len(df.select_dtypes(include=['number']).columns) > 0 else "无数值列"
            }
            return json.dumps(analysis, ensure_ascii=False, indent=2, default=str)
            
        else:
            return f"不支持的操作类型: {operation}"
            
    except Exception as e:
        return f"CSV操作失败: {str(e)}"

FILR_AND_SYS_OPERATION_TOOL = [
    file_operations,
    get_system_info,
    execute_command,
    datetime_operations,
    csv_operations,
]