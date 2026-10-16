"""Data models for Python code AST symbols and signatures."""

from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class ParameterInfo(BaseModel):
    """Metadata about a function or method argument."""
    name: str
    type_hint: Optional[str] = None
    default_val: Optional[str] = None
    is_kwarg: bool = False
    is_vararg: bool = False
    is_optional: bool = False


class FunctionSymbol(BaseModel):
    """Represents a discovered function or method."""
    name: str
    qualified_name: str
    file_path: str
    line_no: int
    signature_str: str
    parameters: List[ParameterInfo] = Field(default_factory=list)
    return_type: Optional[str] = None
    docstring: Optional[str] = None
    is_async: bool = False
    is_method: bool = False
    class_name: Optional[str] = None

    def get_param_names(self) -> List[str]:
        return [p.name for p in self.parameters if p.name not in {"self", "cls"}]


class ClassSymbol(BaseModel):
    """Represents a discovered class."""
    name: str
    file_path: str
    line_no: int
    docstring: Optional[str] = None
    methods: Dict[str, FunctionSymbol] = Field(default_factory=dict)


class SymbolTable(BaseModel):
    """Collection of all discovered symbols in the repository."""
    functions: Dict[str, FunctionSymbol] = Field(default_factory=dict)
    classes: Dict[str, ClassSymbol] = Field(default_factory=dict)
    all_symbol_names: List[str] = Field(default_factory=list)

    def lookup_symbol(self, name: str) -> Optional[FunctionSymbol]:
        """Lookup by simple name or qualified name."""
        if name in self.functions:
            return self.functions[name]
        for fn in self.functions.values():
            if fn.name == name or fn.qualified_name.endswith(f".{name}"):
                return fn
        return None
