"""Regression test for a Spyder LSP client problem: its request ids restarted at the server's ids after it answered
a server request (completion / go to definition replies were dropped)."""

from bloodwork_ide import spyder_patches



def test_request_ids_survive_server_requests():
    from spyder.plugins.completion.providers.languageserver import client as lsp_client
    spyder_patches._patch_lsp()
    Kind = lsp_client.MessageKind
    sent = []

    class Fake:
        language = "rust"
        configurations = {}
        request_seq = 1

    def fake_orig(self, method, params, kind):
        # mimics LSPClient.send: id = request_seq, then request_seq += 1
        sent.append((self.request_seq, method, kind))
        self.request_seq += 1
        return sent[-1][0]

    patched = lsp_client.LSPClient.send
    # the patch wraps whatever send was there; re-wrap our fake the same way
    import types
    orig_closure = patched.__closure__
    assert orig_closure, "patched send should wrap the original"
    cell = next(c for c in orig_closure if callable(c.cell_contents) and c.cell_contents is not patched
                and getattr(c.cell_contents, "__name__", "") == "send")
    saved = cell.cell_contents
    cell.cell_contents = fake_orig
    try:
        f = Fake()
        send = types.MethodType(patched, f)
        for _ in range(5):
            send("textDocument/hover", {}, Kind.REQUEST)          # ids 1..5
        f.request_seq = 0                                          # Spyder sets it to the server's id
        send("window/workDoneProgress/create", None, Kind.RESPONSE)
        new_id = send("textDocument/completion", {}, Kind.REQUEST)
    finally:
        cell.cell_contents = saved
    assert [s[0] for s in sent[:5]] == [1, 2, 3, 4, 5]
    assert sent[5][0] == 0              # the reply keeps the server's id
    assert new_id == 6                  # the client's own numbering continues


