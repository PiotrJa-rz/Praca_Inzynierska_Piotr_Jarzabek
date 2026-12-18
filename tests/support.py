import importlib


def load_attribute(module_name: str, attribute_name: str):
    try:
        module = importlib.import_module(module_name)
        return getattr(module, attribute_name)
    except (ModuleNotFoundError, AttributeError) as error:
        raise AssertionError(
            f"Brak {attribute_name} w module {module_name}"
        ) from error
