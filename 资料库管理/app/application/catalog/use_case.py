from .model import changes, register, context
from .ports import Source, Index


class Catalog:
    def __init__(self, source: Source, index: Index):
        self.source, self.index = source, index

    def diff(self):
        return dict(**changes(self.source.registry(), self.source.scan()),
                    metadata_changed=self.source.fingerprints()!=self.source.registry().get("catalog",{}))

    def build(self, trial=False, moves=(), retire=()):
        if trial:
            return self.index.replace(self.source.read({}, True), lambda: None)
        files = self.source.scan()
        old = self.source.registry()
        inputs = self.source.inputs()
        data, _, _, fingerprints = inputs
        records = register(old, files, moves, retire, declared=data["documents"])
        records["catalog"] = fingerprints
        snapshot = self.source.read(records, inputs=inputs)
        snapshot["registry"] = records
        def commit():
            if (self.source.scan() != files or self.source.registry() != old
                    or self.source.fingerprints()!=records["catalog"]):
                raise ValueError("构建期间文件或编号表变化，请重新执行")
            self.source.commit(records)
        return {**self.index.replace(snapshot, commit), "changes":changes(old, files),
                "metadata_changed": old.get("catalog") != records["catalog"]}

    def search(self, q="", folder="", category="", limit=30, offset=0):
        return self.index.search(q, folder, category, limit, offset)

    def context(self, **criteria):
        return context(self.index.library(), **criteria)
