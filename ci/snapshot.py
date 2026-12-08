"""Safe copy of the live database: python ci/snapshot.py atlas.db snap.db"""
import sqlite3, sys
src, dst = sqlite3.connect(sys.argv[1]), sqlite3.connect(sys.argv[2])
src.backup(dst); dst.close(); src.close()
