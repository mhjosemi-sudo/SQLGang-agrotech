"""Los tests nunca tocan la base de datos real: se fija antes de que ningún módulo cree el engine."""
import os

os.environ["AGROVIVO_DB"] = "sqlite:///test_agrovivo.db"
