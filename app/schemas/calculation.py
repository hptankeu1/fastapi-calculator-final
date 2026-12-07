from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.calculator import CalculationType, compute


class CalculationCreate(BaseModel):
    type: CalculationType = Field(examples=["add"])
    a: float = Field(examples=[10], allow_inf_nan=False)
    b: float = Field(examples=[5], allow_inf_nan=False)

    @model_validator(mode="after")
    def result_is_valid(self):
        try:
            compute(self.type, self.a, self.b)
        except ZeroDivisionError:
            raise ValueError("Cannot divide by zero")
        except OverflowError:
            raise ValueError("Result is out of range")
        return self


class CalculationUpdate(BaseModel):
    """All fields optional; the result is recomputed on the server."""
    type: CalculationType | None = None
    a: float | None = Field(default=None, allow_inf_nan=False)
    b: float | None = Field(default=None, allow_inf_nan=False)

    @model_validator(mode="after")
    def at_least_one_field(self):
        if self.type is None and self.a is None and self.b is None:
            raise ValueError("Provide at least one of: type, a, b")
        return self


class CalculationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: CalculationType
    a: float
    b: float
    result: float
    user_id: int
    created_at: datetime
    updated_at: datetime
