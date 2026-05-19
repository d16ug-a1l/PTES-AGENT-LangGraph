"""黑板系统（Blackboard）- Agent间共享知识库

黑板是Agent间信息交换的核心媒介，替代两两直接通信。
本实现为内存版本，接口兼容后续PostgreSQL持久化扩展。

设计参考:
    - document/architecture.md 第3节
    - document/requirements/blackboard.md
"""

import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


def _utc_now() -> datetime:
    """获取当前UTC时间"""
    return datetime.now(timezone.utc)


class BlackboardEntry(BaseModel):
    """黑板条目 - Agent产出的结构化信息"""

    id: UUID = Field(default_factory=uuid4)
    task_id: UUID
    entry_type: str
    key: str
    value: Dict[str, Any]
    confidence: float = Field(ge=0.0, le=1.0, default=0.5)
    source_agent: str
    source_tool: Optional[str] = None
    created_at: datetime = Field(default_factory=_utc_now)
    updated_at: datetime = Field(default_factory=_utc_now)
    tags: List[str] = Field(default_factory=list)
    is_verified: bool = False
    version: int = Field(default=1, ge=1)


class BlackboardSubscription(BaseModel):
    """黑板订阅 - Agent对特定信息类型的监听"""

    agent_id: str
    entry_types: List[str] = Field(default_factory=list)
    # 使用Any以兼容同步/异步回调函数，避免Pydantic对Callable的严格校验
    callback: Optional[Any] = None


class WriteResult(BaseModel):
    """写入操作结果"""

    entry: BlackboardEntry
    action: str  # created / merged / conflict
    previous_entry: Optional[BlackboardEntry] = None


class Blackboard:
    """黑板系统核心类

    职责：
    - 维护按任务隔离的信息存储
    - 支持写入、读取、更新、订阅
    - 自动去重合并与冲突检测
    - 乐观锁并发控制（内存版使用asyncio.Lock）
    """

    def __init__(self) -> None:
        # task_id -> {entry_key -> BlackboardEntry}
        self._store: Dict[UUID, Dict[str, BlackboardEntry]] = {}

        # task_id -> [BlackboardSubscription]
        self._subscriptions: Dict[UUID, List[BlackboardSubscription]] = {}

        # task_id -> [conflict_record]
        self._conflicts: Dict[UUID, List[Dict[str, Any]]] = {}

        self._lock = asyncio.Lock()

    async def write(self, entry: BlackboardEntry) -> WriteResult:
        """写入黑板条目

        写入策略：
        - 同一task_id + key不存在：直接创建
        - 同一key存在且value相同：合并，提升置信度
        - 同一key存在且value不同：标记冲突，返回conflict
        """
        async with self._lock:
            task_id = entry.task_id

            if task_id not in self._store:
                self._store[task_id] = {}
            if task_id not in self._subscriptions:
                self._subscriptions[task_id] = []
            if task_id not in self._conflicts:
                self._conflicts[task_id] = []

            store = self._store[task_id]
            existing = store.get(entry.key)

            if existing is None:
                store[entry.key] = entry
                await self._notify(task_id, entry)
                return WriteResult(entry=entry, action="created")

            if existing.value == entry.value:
                # 信息一致，合并提升置信度
                existing.confidence = min(
                    1.0, max(existing.confidence, entry.confidence) + 0.1
                )
                existing.updated_at = _utc_now()
                existing.version += 1
                if entry.source_agent not in existing.tags:
                    existing.tags.append(entry.source_agent)
                await self._notify(task_id, existing)
                return WriteResult(
                    entry=existing, action="merged", previous_entry=existing
                )

            # 信息冲突
            self._record_conflict(task_id, existing, entry)
            return WriteResult(
                entry=existing, action="conflict", previous_entry=existing
            )

    async def read(
        self,
        task_id: UUID,
        entry_types: Optional[List[str]] = None,
        min_confidence: float = 0.0,
        tags: Optional[List[str]] = None,
        keyword: Optional[str] = None,
        sort_by_confidence: bool = True,
    ) -> List[BlackboardEntry]:
        """读取黑板信息

        支持多维度筛选：类型、置信度、标签、关键词
        """
        async with self._lock:
            store = self._store.get(task_id, {})
            entries = list(store.values())

        # 类型筛选
        if entry_types:
            entries = [e for e in entries if e.entry_type in entry_types]

        # 置信度筛选
        if min_confidence > 0.0:
            entries = [e for e in entries if e.confidence >= min_confidence]

        # 标签筛选（OR逻辑）
        if tags:
            entries = [
                e for e in entries if any(t in e.tags for t in tags)
            ]

        # 关键词模糊匹配（key和value）
        if keyword:
            entries = [
                e for e in entries
                if keyword in e.key or keyword in str(e.value)
            ]

        if sort_by_confidence:
            entries.sort(key=lambda e: e.confidence, reverse=True)

        return entries

    async def update(
        self,
        task_id: UUID,
        entry_id: UUID,
        value: Optional[Dict[str, Any]] = None,
        confidence: Optional[float] = None,
        is_verified: Optional[bool] = None,
        expected_version: Optional[int] = None,
    ) -> Optional[BlackboardEntry]:
        """更新黑板条目（支持乐观锁）

        Args:
            expected_version: 乐观锁版本号，若提供则校验当前版本
        """
        async with self._lock:
            store = self._store.get(task_id, {})
            target: Optional[BlackboardEntry] = None
            for e in store.values():
                if e.id == entry_id:
                    target = e
                    break

            if target is None:
                return None

            if expected_version is not None and target.version != expected_version:
                raise ValueError(
                    f"乐观锁冲突: 期望版本{expected_version}, "
                    f"实际版本{target.version}"
                )

            if value is not None:
                target.value = value
            if confidence is not None:
                target.confidence = confidence
            if is_verified is not None:
                target.is_verified = is_verified

            target.updated_at = _utc_now()
            target.version += 1

            await self._notify(task_id, target)
            return target

    async def subscribe(
        self, task_id: UUID, subscription: BlackboardSubscription
    ) -> None:
        """订阅特定任务的黑板变更"""
        async with self._lock:
            if task_id not in self._subscriptions:
                self._subscriptions[task_id] = []
            self._subscriptions[task_id].append(subscription)

    async def get_conflicts(
        self, task_id: UUID
    ) -> List[Dict[str, Any]]:
        """获取指定任务的冲突记录"""
        async with self._lock:
            return list(self._conflicts.get(task_id, []))

    async def get_statistics(self, task_id: UUID) -> Dict[str, Any]:
        """获取任务黑板统计信息"""
        async with self._lock:
            store = self._store.get(task_id, {})
            entries = list(store.values())

        type_counts: Dict[str, int] = {}
        verified_count = 0
        total_confidence = 0.0

        for e in entries:
            type_counts[e.entry_type] = type_counts.get(e.entry_type, 0) + 1
            if e.is_verified:
                verified_count += 1
            total_confidence += e.confidence

        return {
            "total_entries": len(entries),
            "type_distribution": type_counts,
            "verified_count": verified_count,
            "conflict_count": len(self._conflicts.get(task_id, [])),
            "avg_confidence": round(total_confidence / len(entries), 2)
            if entries else 0.0,
        }

    async def _notify(
        self, task_id: UUID, entry: BlackboardEntry
    ) -> None:
        """变更通知：向订阅者推送更新"""
        subs = self._subscriptions.get(task_id, [])
        for sub in subs:
            if not sub.entry_types or entry.entry_type in sub.entry_types:
                if sub.callback is not None:
                    try:
                        if asyncio.iscoroutinefunction(sub.callback):
                            await sub.callback(entry.entry_type, entry)
                        else:
                            sub.callback(entry.entry_type, entry)
                    except Exception:
                        # 回调异常不应影响黑板核心功能
                        pass

    def _record_conflict(
        self,
        task_id: UUID,
        existing: BlackboardEntry,
        incoming: BlackboardEntry,
    ) -> None:
        """记录信息冲突"""
        if task_id not in self._conflicts:
            self._conflicts[task_id] = []
        self._conflicts[task_id].append({
            "existing": existing,
            "incoming": incoming,
            "detected_at": _utc_now(),
        })
