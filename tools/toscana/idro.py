"""Reticolo idrografico dal DEM: priority-flood + D8, accumulo, tracciati dei corsi d'acqua."""
import heapq
import numpy as np

D8 = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


def fill_and_receivers(z):
    """Priority-flood con epsilon: restituisce DEM riempito e indice del ricevente (-1 = uscita)."""
    n, m = z.shape
    filled = np.full(z.shape, np.inf)
    rec = np.full(z.size, -1, dtype=np.int64)
    seen = np.zeros(z.shape, bool)
    h = []
    for r in range(n):
        for c in (0, m - 1):
            heapq.heappush(h, (z[r, c], r, c)); seen[r, c] = True; filled[r, c] = z[r, c]
    for c in range(1, m - 1):
        for r in (0, n - 1):
            heapq.heappush(h, (z[r, c], r, c)); seen[r, c] = True; filled[r, c] = z[r, c]
    while h:
        e, r, c = heapq.heappop(h)
        for dr, dc in D8:
            rr, cc = r + dr, c + dc
            if 0 <= rr < n and 0 <= cc < m and not seen[rr, cc]:
                seen[rr, cc] = True
                ne = max(z[rr, cc], e + 1e-3)
                filled[rr, cc] = ne
                rec[rr * m + cc] = r * m + c     # scorre verso la cella da cui è stato raggiunto
                heapq.heappush(h, (ne, rr, cc))
    return filled, rec


def accumulate(filled, rec):
    order = np.argsort(-filled.ravel(), kind='stable')
    acc = np.ones(filled.size)
    for i in order:
        j = rec[i]
        if j >= 0:
            acc[j] += acc[i]
    return acc.reshape(filled.shape)


def trace(acc, rec, thr, min_len=8):
    """Polilinee (liste di indici) dei tratti con accumulo > thr, dalla sorgente alla confluenza/uscita."""
    m = acc.shape[1]
    a = acc.ravel()
    ch = a > thr
    up = np.zeros(a.size, int)
    for i in np.where(ch)[0]:
        j = rec[i]
        if j >= 0 and ch[j]: up[j] += 1
    heads = np.where(ch & (up == 0))[0]
    done = np.zeros(a.size, bool)
    lines = []
    for hd in heads:
        line = [hd]; i = hd
        while True:
            j = rec[i]
            if j < 0 or not ch[j]: break
            line.append(j)
            if done[j]: break
            done[j] = True; i = j
        if len(line) >= min_len:
            lines.append([(k // m, k % m) for k in line])
    return lines
