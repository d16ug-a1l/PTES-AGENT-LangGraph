"""PTES 全局状态定义（LangGraph State）

作为Agent间短期记忆的载体，在各节点间显式传递。
通过Checkpointer可实现长期记忆持久化。

设计参考: document/architecture.md 第6节
"""

from typing import Annotated, Any, Dict, List, Optional, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class PTESState(TypedDict):
    """PTES渗透测试任务的全局共享状态"""

    task_id: str
    target: str
    scope: List[str]
    phase: str
    intelligence: Dict[str, Any]
    threats: List[Dict[str, Any]]
    vulnerabilities: List[Dict[str, Any]]
    exploitation: Dict[str, Any]
    post_exploitation: Dict[str, Any]
    report: str
    logs: List[str]
    graph_node_id: str
    path_history: List[str]
    checkpoint_id: Optional[str]
    blackboard_version: int
    context_package: Dict[str, Any]

    # 使用add_messages确保多Agent写入messages时自动追加，不会互相覆盖
    messages: Annotated[List[BaseMessage], add_messages]
