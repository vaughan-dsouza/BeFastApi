import pprint
import sys

def dd(*args):
    print("\n====== DEBUG DUMP ======")
    for arg in args:
         pprint.pprint(arg)
    print("========================\n")
    sys.exit()

def dump(*args):
    print("\n🐍 DUMP ============================")
    for arg in args:
        pprint.pprint(arg)
    print("===================================\n")