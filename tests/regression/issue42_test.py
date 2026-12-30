"""Verify UTF-8 source generation even on non-UTF-8 text encodings."""

from io import BytesIO

import matplotlib.pyplot as plt
import pytest

import mpl_typst.backend as backend
from mpl_typst import rc_context


@pytest.mark.parametrize('destination', ['buffer', 'path', 'str'])
def test_print_typ_non_utf8_locale(destination, tmp_path, monkeypatch):
    # Simulate a legacy system encoding without changing the process locale
    # or needing a particular OS. Only the backend's text I/O is affected.
    def legacy_open(file, mode='r', *args, **kwargs):
        if 'b' not in mode:
            kwargs.setdefault('encoding', 'cp1252')
        return open(file, mode, *args, **kwargs)

    monkeypatch.setattr(backend, 'open', legacy_open, raising=False)

    # Include a non-ASCII marker in the source template to verify decoding
    # as well as encoding; a stock ASCII template cannot detect mojibake.
    marker = '// Typst template: café π'
    prologue = tmp_path / 'prologue.typ'
    prologue.write_text(
        backend.PROLOGUE.read_text(encoding='utf-8') + '\n' + marker + '\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(backend, 'PROLOGUE', prologue)

    output = tmp_path / 'output.typ'
    buffer = BytesIO()
    target = {
        'buffer': buffer, 'path': output, 'str': str(output),
    }[destination]

    with rc_context({'axes.unicode_minus': True}):
        fig, ax = plt.subplots()
        try:
            ax.plot([-1, 0, 1], [0, 1, 0])
            ax.set_xticks([-1, 0, 1])
            fig.savefig(target, format='typ')
        finally:
            plt.close(fig)

    data = (buffer.getvalue() if destination == 'buffer'
            else output.read_bytes())
    source = data.decode('utf-8')
    assert '−1' in source
    assert marker in source
