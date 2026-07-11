from dataclasses import dataclass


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
        return cls(**data)
