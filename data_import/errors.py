class DataImportError(RuntimeError):
    """Controlled error reported by the local data import pipeline."""


class DataValidationError(DataImportError):
    """Input data does not satisfy the importer contract."""


class AreaRegistryError(DataImportError):
    """An area code is missing or invalid in the registry."""
