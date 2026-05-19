"""黑板系统单元测试"""

import pytest
from uuid import UUID, uuid4

from src.core.blackboard import (
    Blackboard,
    BlackboardEntry,
    BlackboardSubscription,
)


@pytest.fixture
def blackboard() -> Blackboard:
    return Blackboard()


@pytest.fixture
def sample_task_id() -> UUID:
    return uuid4()


class TestBlackboardWrite:
    """测试写入功能"""

    @pytest.mark.asyncio
    async def test_create_new_entry(
        self, blackboard: Blackboard, sample_task_id: UUID
    ) -> None:
        entry = BlackboardEntry(
            task_id=sample_task_id,
            entry_type="ip",
            key="192.168.1.1",
            value={"ports": [80, 443]},
            confidence=0.9,
            source_agent="PortScanAgent",
        )
        result = await blackboard.write(entry)

        assert result.action == "created"
        assert result.entry.key == "192.168.1.1"

    @pytest.mark.asyncio
    async def test_merge_same_value(
        self, blackboard: Blackboard, sample_task_id: UUID
    ) -> None:
        entry1 = BlackboardEntry(
            task_id=sample_task_id,
            entry_type="domain",
            key="example.com",
            value={"ip": "1.1.1.1"},
            confidence=0.7,
            source_agent="DNSAgent",
        )
        await blackboard.write(entry1)

        entry2 = BlackboardEntry(
            task_id=sample_task_id,
            entry_type="domain",
            key="example.com",
            value={"ip": "1.1.1.1"},
            confidence=0.8,
            source_agent="WHOISAgent",
        )
        result = await blackboard.write(entry2)

        assert result.action == "merged"
        # 置信度应提升（max(0.7, 0.8) + 0.1 = 0.9）
        assert result.entry.confidence == pytest.approx(0.9)

    @pytest.mark.asyncio
    async def test_conflict_different_value(
        self, blackboard: Blackboard, sample_task_id: UUID
    ) -> None:
        entry1 = BlackboardEntry(
            task_id=sample_task_id,
            entry_type="ip",
            key="192.168.1.1",
            value={"os": "Linux"},
            confidence=0.8,
            source_agent="OSINTAgent",
        )
        await blackboard.write(entry1)

        entry2 = BlackboardEntry(
            task_id=sample_task_id,
            entry_type="ip",
            key="192.168.1.1",
            value={"os": "Windows"},
            confidence=0.9,
            source_agent="PortScanAgent",
        )
        result = await blackboard.write(entry2)

        assert result.action == "conflict"
        conflicts = await blackboard.get_conflicts(sample_task_id)
        assert len(conflicts) == 1


class TestBlackboardRead:
    """测试读取功能"""

    @pytest.mark.asyncio
    async def test_read_by_type(
        self, blackboard: Blackboard, sample_task_id: UUID
    ) -> None:
        await blackboard.write(
            BlackboardEntry(
                task_id=sample_task_id,
                entry_type="ip",
                key="10.0.0.1",
                value={},
                confidence=0.5,
                source_agent="TestAgent",
            )
        )
        await blackboard.write(
            BlackboardEntry(
                task_id=sample_task_id,
                entry_type="domain",
                key="test.com",
                value={},
                confidence=0.6,
                source_agent="TestAgent",
            )
        )

        ips = await blackboard.read(sample_task_id, entry_types=["ip"])
        assert len(ips) == 1
        assert ips[0].entry_type == "ip"

    @pytest.mark.asyncio
    async def test_read_sort_by_confidence(
        self, blackboard: Blackboard, sample_task_id: UUID
    ) -> None:
        for i in range(3):
            await blackboard.write(
                BlackboardEntry(
                    task_id=sample_task_id,
                    entry_type="port",
                    key=f"port_{i}",
                    value={"num": i},
                    confidence=0.3 + i * 0.3,
                    source_agent="TestAgent",
                )
            )

        results = await blackboard.read(sample_task_id)
        assert results[0].confidence >= results[1].confidence
        assert results[1].confidence >= results[2].confidence

    @pytest.mark.asyncio
    async def test_read_by_keyword(
        self, blackboard: Blackboard, sample_task_id: UUID
    ) -> None:
        await blackboard.write(
            BlackboardEntry(
                task_id=sample_task_id,
                entry_type="service",
                key="nginx",
                value={"version": "1.18"},
                confidence=0.8,
                source_agent="TestAgent",
            )
        )

        results = await blackboard.read(sample_task_id, keyword="1.18")
        assert len(results) == 1


class TestBlackboardUpdate:
    """测试更新与乐观锁"""

    @pytest.mark.asyncio
    async def test_update_with_version(
        self, blackboard: Blackboard, sample_task_id: UUID
    ) -> None:
        entry = BlackboardEntry(
            task_id=sample_task_id,
            entry_type="service",
            key="http",
            value={"version": "1.0"},
            confidence=0.5,
            source_agent="ProbeAgent",
        )
        await blackboard.write(entry)

        updated = await blackboard.update(
            sample_task_id,
            entry.id,
            value={"version": "2.0"},
            expected_version=1,
        )

        assert updated is not None
        assert updated.value["version"] == "2.0"
        assert updated.version == 2

    @pytest.mark.asyncio
    async def test_optimistic_lock_failure(
        self, blackboard: Blackboard, sample_task_id: UUID
    ) -> None:
        entry = BlackboardEntry(
            task_id=sample_task_id,
            entry_type="service",
            key="ssh",
            value={"port": 22},
            confidence=0.9,
            source_agent="ProbeAgent",
        )
        await blackboard.write(entry)

        with pytest.raises(ValueError, match="乐观锁冲突"):
            await blackboard.update(
                sample_task_id,
                entry.id,
                value={"port": 2222},
                expected_version=999,
            )


class TestBlackboardSubscription:
    """测试订阅通知"""

    @pytest.mark.asyncio
    async def test_sync_callback(
        self, blackboard: Blackboard, sample_task_id: UUID
    ) -> None:
        notifications: list = []

        def callback(entry_type: str, entry: BlackboardEntry) -> None:
            notifications.append((entry_type, entry.key))

        await blackboard.subscribe(
            sample_task_id,
            BlackboardSubscription(
                agent_id="AnalystAgent",
                entry_types=["vulnerability"],
                callback=callback,
            ),
        )

        await blackboard.write(
            BlackboardEntry(
                task_id=sample_task_id,
                entry_type="vulnerability",
                key="CVE-2021-44228",
                value={"severity": "critical"},
                confidence=0.95,
                source_agent="VulnAgent",
            )
        )

        assert len(notifications) == 1
        assert notifications[0][0] == "vulnerability"

    @pytest.mark.asyncio
    async def test_async_callback(
        self, blackboard: Blackboard, sample_task_id: UUID
    ) -> None:
        notifications: list = []

        async def callback(entry_type: str, entry: BlackboardEntry) -> None:
            notifications.append((entry_type, entry.key))

        await blackboard.subscribe(
            sample_task_id,
            BlackboardSubscription(
                agent_id="AsyncAgent",
                entry_types=["ip"],
                callback=callback,
            ),
        )

        await blackboard.write(
            BlackboardEntry(
                task_id=sample_task_id,
                entry_type="ip",
                key="8.8.8.8",
                value={},
                confidence=0.99,
                source_agent="DNSAgent",
            )
        )

        assert len(notifications) == 1
        assert notifications[0][1] == "8.8.8.8"


class TestBlackboardStatistics:
    """测试统计功能"""

    @pytest.mark.asyncio
    async def test_get_statistics(
        self, blackboard: Blackboard, sample_task_id: UUID
    ) -> None:
        await blackboard.write(
            BlackboardEntry(
                task_id=sample_task_id,
                entry_type="ip",
                key="1.1.1.1",
                value={},
                confidence=0.8,
                source_agent="AgentA",
                is_verified=True,
            )
        )
        await blackboard.write(
            BlackboardEntry(
                task_id=sample_task_id,
                entry_type="domain",
                key="x.com",
                value={},
                confidence=0.6,
                source_agent="AgentB",
            )
        )

        stats = await blackboard.get_statistics(sample_task_id)
        assert stats["total_entries"] == 2
        assert stats["verified_count"] == 1
        assert stats["avg_confidence"] == pytest.approx(0.7)
        assert stats["type_distribution"]["ip"] == 1
        assert stats["type_distribution"]["domain"] == 1
