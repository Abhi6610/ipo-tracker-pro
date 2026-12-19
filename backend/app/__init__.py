import os
import sys

# Avoid Windows Application Control blocks on freshly downloaded SQLAlchemy Cython extensions
if sys.platform == "win32":
    os.environ.setdefault("DISABLE_SQLALCHEMY_CEXT", "1")
