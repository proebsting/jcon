#  validate.py SCHEMA FILE.json... -- validate JSON files against a schema
#
#  SCHEMA is tran/jcon-ast.schema.json or tran/jcon-ir.schema.json.  This
#  needs the Python package "jsonschema"; the test suite has a checker of
#  its own (test/schemachk.icn) that does not.  Run with "python3 -I" from
#  an environment that has the package.  The exit status is 1 if a file
#  is invalid.

import json, sys
from jsonschema import Draft202012Validator

schema = json.load(open(sys.argv[1]))
Draft202012Validator.check_schema(schema)
validator = Draft202012Validator(schema)
valid = invalid = 0
for path in sys.argv[2:]:
    doc = json.load(open(path, encoding='latin-1'))
    if validator.is_valid(doc):
        valid += 1
    else:
        invalid += 1
        if invalid <= 5:
            e = next(validator.iter_errors(doc))
            print(path, list(e.absolute_path)[:8], e.message[:200])
print('schema is well formed; valid %d, invalid %d' % (valid, invalid))
sys.exit(1 if invalid else 0)
