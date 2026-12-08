"""Pydantic models validating the processed inputs."""

from pydantic import BaseModel, Field, field_validator, model_validator


class PeriodFinancials(BaseModel):
    as_of: str
    interest_income_idr_bn: float = Field(gt=0)
    interest_expense_idr_bn: float = Field(gt=0)
    net_interest_income_idr_bn: float = Field(gt=0)
    nim_dec: float = Field(gt=0, lt=0.2)
    ldr_dec: float = Field(gt=0, lt=2)

    @model_validator(mode="after")
    def _nii_ties(self):
        diff = self.interest_income_idr_bn - self.interest_expense_idr_bn
        if abs(diff - self.net_interest_income_idr_bn) > 1e-6:
            raise ValueError("interest income minus expense does not equal NII")
        return self


class AttributionInputs(BaseModel):
    bank: str
    basis: str
    months_in_period: int = Field(gt=0, le=12)
    p0: PeriodFinancials
    p1: PeriodFinancials


class UpstreamHeader(BaseModel):
    project: str
    as_of: str
    generated_at: str
    units: dict
    data_gaps: list[str]

    @field_validator("as_of")
    @classmethod
    def _cutoff(cls, v):
        if v != "2026-11-30":
            raise ValueError("upstream as_of must be the 2026-11-30 cutoff")
        return v


class Limit(BaseModel):
    value_dec: float
    citation: str
    sources_row: str
