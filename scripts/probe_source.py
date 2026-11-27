"""Inspect only a pinned public Parquet footer, with a hard transfer cap."""
import io
import json
import urllib.request
from pathlib import Path
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
REVISION = 'fac8dcf86146c8773ef020095c5694c9b2bc98d7'
URL = f'https://huggingface.co/datasets/lmarena-ai/search-arena-24k/resolve/{REVISION}/data/search-arena-chat-24k.parquet'
SIZE = 400678009


class RangeFile(io.RawIOBase):
    def __init__(self, url, size, limit=4 * 1024 * 1024):
        self.url, self.size, self.limit = url, size, limit
        self.position = self.transferred = self.requests = 0
        self.cache = {}

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=0):
        target = offset if whence == 0 else self.position + offset if whence == 1 else self.size + offset
        if not 0 <= target <= self.size:
            raise ValueError('Seek outside source')
        self.position = target
        return target

    def read(self, count=-1):
        if count < 0:
            raise ValueError('Whole-file read refused')
        count = min(count, self.size - self.position)
        if not count:
            return b''
        if count > 512 * 1024:
            return b''.join(self.read(min(512 * 1024, count - offset)) for offset in range(0, count, 512 * 1024))
        key = self.position, count
        if key not in self.cache:
            if self.transferred + count > self.limit:
                raise ValueError('Range transfer cap exceeded')
            request = urllib.request.Request(self.url, headers={'Range': f'bytes={self.position}-{self.position + count - 1}'})
            with urllib.request.urlopen(request, timeout=25) as response:
                if response.status != 206:
                    raise ValueError('Server did not honor range request')
                body = response.read(count + 1)
                if len(body) != count:
                    raise ValueError('Wrong range length')
                self.url = response.geturl()
            self.cache[key] = body
            self.transferred += count
            self.requests += 1
        self.position += count
        return self.cache[key]


if __name__ == '__main__':
    source = RangeFile(URL, SIZE)
    parquet = pq.ParquetFile(source)
    columns = []
    for index in range(parquet.metadata.num_columns):
        columns.append({'path': parquet.metadata.row_group(0).column(index).path_in_schema,
                        'compressed_bytes': sum(parquet.metadata.row_group(group).column(index).total_compressed_size
                                                for group in range(parquet.metadata.num_row_groups))})
    report = {'url': URL, 'source_bytes': SIZE, 'rows': parquet.metadata.num_rows,
              'row_groups': parquet.metadata.num_row_groups, 'columns': columns,
              'footer_body_bytes': source.transferred, 'http_requests': source.requests,
              'values_read': False}
    (ROOT / 'sources/parquet-footer.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k not in ['url', 'columns']}, indent=2))
    print(json.dumps(columns, indent=2))
