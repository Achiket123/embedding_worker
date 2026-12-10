from dataclasses import dataclass, fields


@dataclass(slots=True)
class JobEntity:
    id: int | None = None
    action: str = ""
    file_path: str = ""
    file_name: str = ""
    file_type: str = ""
    status: str = ""
    file_id: int | None = None
    organisation_id: int | None = None
    uploaded_by: int | None = None

    @classmethod
    def from_map(cls, data: dict) -> "JobEntity":
        known_fields = {f.name for f in fields(cls) if f.init}
        return cls(**{k: v for k, v in data.items() if k in known_fields})
