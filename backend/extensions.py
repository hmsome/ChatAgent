"""Flask 扩展实例。

单独放到一个文件里，是为了避免循环导入：
models.py 需要 db，app.py 也需要 db，两者都从本文件导入同一个实例。
"""
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS

db = SQLAlchemy()
cors = CORS()
