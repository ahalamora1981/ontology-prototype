"""Domain Registry: loads pluggable industry ontology packs (YAML) & mounts their DuckDB databases."""

from __future__ import annotations

import importlib.util
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from app.config import DATA_DIR, DOMAINS_DIR
from app.core.db_engine import get_table_row_counts, introspect_bare_ddl


@dataclass
class DomainPack:
    id: str
    name: str
    short_name: str
    version: str
    industry: str
    description: str
    reference_date: str
    db_path: Path
    raw: dict[str, Any]
    bare_ddl: str
    table_counts: dict[str, int]

    @property
    def entities(self) -> list[dict[str, Any]]:
        return self.raw.get("entities", [])

    @property
    def relations(self) -> list[dict[str, Any]]:
        return self.raw.get("relations", [])

    @property
    def metrics(self) -> list[dict[str, Any]]:
        return self.raw.get("metrics", [])

    @property
    def rules(self) -> list[dict[str, Any]]:
        return self.raw.get("rules", [])

    @property
    def actions(self) -> list[dict[str, Any]]:
        return self.raw.get("actions", [])

    @property
    def stages(self) -> list[dict[str, Any]]:
        return self.raw.get("stages", [])

    @property
    def demo_questions(self) -> list[dict[str, Any]]:
        return self.raw.get("demo_questions", [])

    def entity_by_table(self) -> dict[str, str]:
        return {e["physical_table"].lower(): e["id"] for e in self.entities if e.get("physical_table")}

    def to_summary_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "short_name": self.short_name,
            "version": self.version,
            "industry": self.industry,
            "description": self.description,
            "reference_date": self.reference_date,
            "entity_count": len(self.entities),
            "relation_count": len(self.relations),
            "metric_count": len(self.metrics),
            "rule_count": len(self.rules),
            "action_count": len(self.actions),
            "total_rows": sum(self.table_counts.values()),
        }

    def to_full_ontology_dict(self) -> dict[str, Any]:
        enriched_entities = []
        for ent in self.entities:
            tbl = ent.get("physical_table", "")
            enriched_entities.append({
                **ent,
                "row_count": self.table_counts.get(tbl, 0),
            })
        return {
            "domain": self.to_summary_dict(),
            "stages": self.stages,
            "entities": enriched_entities,
            "relations": self.relations,
            "metrics": self.metrics,
            "rules": self.rules,
            "actions": self.actions,
            "demo_questions": self.demo_questions,
            "table_counts": self.table_counts,
        }


class DomainRegistry:
    def __init__(self) -> None:
        self._packs: dict[str, DomainPack] = {}
        self.reload()

    def _ensure_db(self, domain_dir: Path, db_path: Path) -> None:
        if db_path.exists():
            return
        gen_file = domain_dir / "generator.py"
        if not gen_file.exists():
            raise FileNotFoundError(f"Missing DuckDB {db_path} and generator {gen_file}")
        spec = importlib.util.spec_from_file_location(f"gen_{domain_dir.name}", gen_file)
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for attr in dir(mod):
            if attr.startswith("generate_") and attr.endswith("_db"):
                getattr(mod, attr)(db_path)
                return
        raise RuntimeError(f"No generate_*_db function found in {gen_file}")

    def reload(self) -> None:
        self._packs.clear()
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        for yaml_path in sorted(DOMAINS_DIR.glob("*/ontology.yaml")):
            raw = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
            meta = raw["domain"]
            db_path = DATA_DIR / meta["db_file"]
            self._ensure_db(yaml_path.parent, db_path)
            pack = DomainPack(
                id=meta["id"],
                name=meta["name"],
                short_name=meta.get("short_name", meta["name"]),
                version=meta.get("version", "1.0.0"),
                industry=meta.get("industry", "General"),
                description=meta.get("description", ""),
                reference_date=meta.get("reference_date", "2026-12-24"),
                db_path=db_path,
                raw=raw,
                bare_ddl=introspect_bare_ddl(db_path),
                table_counts=get_table_row_counts(db_path),
            )
            self._packs[pack.id] = pack

    def list_domains(self) -> list[dict[str, Any]]:
        # Ensure pharma-supply-chain appears first as primary demo pack
        ordered = sorted(
            self._packs.values(),
            key=lambda p: (0 if p.id == "pharma-supply-chain" else 1, p.id),
        )
        return [p.to_summary_dict() for p in ordered]

    def get(self, domain_id: str) -> DomainPack:
        if domain_id not in self._packs:
            raise KeyError(f"Domain pack not found: {domain_id}")
        return self._packs[domain_id]


domain_registry = DomainRegistry()
