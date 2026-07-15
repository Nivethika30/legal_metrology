import json

from rule_engine.updater.document_merger import DocumentMerger

merger = DocumentMerger()

merged = merger.merge()

print(

    json.dumps(

        merged,

        indent=4

    )

)