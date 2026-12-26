#!/usr/bin/env python3
"""motion_keys.py — the frames that FIX the motion, chosen by the motion itself instead of a clock.

A sheet at a fixed interval shows whatever the interval lands on: two frames of a rest, and never the turn between them.
This one measures how fast the picture moves at every frame and keeps, per shot:
  first · last   the shot's two ends (a held picture gives its first frame only)
  rest           the pose just before a move starts
  settle         the pose the move ends in
  turn           a dip in speed inside a move — an extreme, a reversal that slows; one at constant speed shows no dip and is left
                 to the coverage frames, which miss it when what turns is small in the picture. A candidate, not a finding: a thing
                 that crosses from block to block at constant speed dips as well
  between        after those, the frame least like any frame already kept — a second of distance counts as a small
                 difference, so a long rest still gets a frame now and then — until every frame is within --cover or the
                 shot is full: slow changes, long moves and talking heads get their share
Speed = the most-changed block of a 12 × 8 grid (8 × 12 on a vertical picture), so a hand moving in a wide counts as much
as the whole frame; at 24 fps a drawing held on twos or threes stays one move (a longer hold splits it). Moves take at most two thirds of --max, the
biggest first, and a pose already shown is skipped; the rest is coverage. The printed cover is the largest picture change between any
frame of the shot and the kept frame most like it: how much the sheet does not show.

Frames are the file's own, at their own times: a window, a fractional or a variable rate, a rotation and a non-square pixel
are read as they are; only the file's first video stream is read. The whole file is read first, a window or
not (two full decodes: the frame times, then the damage), and one that does not decode cleanly, or whose times do not rise from frame to
frame (a raw join of two streams) or whose picture changes size, pixel format or
pixel shape, is refused.

It chooses frames to LOOK at. It is no verdict and no replacement for the every-frame read of a named state: a defect that
lives on one frame between two key frames is not on the sheet. The sheet is a survey image.

  motion_keys.py <video> [--out <sheet.jpg>] [--from s --to s] [--cuts s,…|none] [--max 12] [--width 270] [--json <file>] [--every]
  motion_keys.py --selftest
--from --to  a stretch of the file: a time rounded to the millisecond still means its own frame. Bounds off another tool's clock are
         given a tenth of a second wider; the table then shows whether the cut read set the neighbours' frames apart. A soft join it did
         not cut is given in --cuts
--cuts   the shot joins in seconds, or by frame number as the table prints them (f496); default = qc_seed.py's read (its 48 × 27 grey thumb, > 0.12 and > 3 × the ±12 median), on
         the file's own frames: on a VARIABLE rate the two can name different cuts, because qc_seed.py counts frames at an even
         rate, repeating and dropping some — there, give the joins
--every  no choosing and no shots: every frame of --from … --to (120 at most) with its number, its time and its change from the frame
         before, to find the exact frame of a join
--out    a sheet taller than 4000 px goes on in <name>-p2.jpg, -p3.jpg …
--moving the block speed above which the picture counts as moving (0–1); a lead, see INSTRUMENTS.md
Pattern: rea-video's key-frame pass (`video-production` CONTEXT-MAP), re-authored: moves are read off the frame changes
themselves, so a settle lands on its own frame, and the coverage frames are ours — on real takes the motion events alone
gave a talking head one frame and a handheld shot no more than even spacing does.
Sentinel: MOTION-KEYS ok.
"""
import argparse, json, os, subprocess, sys, tempfile
import numpy as np

HOLD_S = 0.12          # changes closer together than this are one move (a drawing on threes at 24 fps changes every 0.125 s)
IMPORTANCE = {'rest': 1.0, 'settle': 1.0, 'turn': 0.6}
PULL_S = 0.02          # one second away counts as this much unlikeness, so equal candidates spread over the shot
MAX_FRAMES = 20000     # about 11 minutes at 30 fps, 400 MB of grey frames: a longer file is read in windows
HELD = 0.012           # a shot whose every frame is this close to its first one is a held picture (encode noise read 0.001–0.012), unless --cover asks for less
MS = 0.0006            # a bound printed to the millisecond may sit this far past its frame


def probe(path):
    """(display width, display height, [each frame's time in seconds from the start of the file], how long the last one stays):
    the sample aspect and a rotation tag applied, the times decoded — never a rate multiplied by a count"""
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                        'frame=best_effort_timestamp_time,duration_time,pkt_duration_time,width,height,pix_fmt,sample_aspect_ratio:stream=width,height,sample_aspect_ratio:stream_side_data=rotation:format=start_time',
                        '-of', 'json', path], capture_output=True, text=True)
    j = json.loads(r.stdout or '{}')
    if not j.get('streams') or not j.get('frames'): sys.exit(f'no video frame in {path}: {r.stderr.strip()[-200:]}')
    f = subprocess.run(['ffmpeg', '-v', 'warning', '-nostdin', '-i', path, '-map', '0:v:0', '-fps_mode', 'passthrough', '-f', 'null', '-'], capture_output=True, text=True)   # a corrupt picture is a mere warning, and only here
    bad = r.stderr.strip().splitlines() or [x for x in f.stderr.splitlines() if 'corrupt decoded frame' in x] or (['ffmpeg stopped: ' + f.stderr.strip()[-160:]] if f.returncode else [])
    if bad: sys.exit(f'{path} does not decode cleanly, so its frames cannot be trusted: {bad[0][-200:]}')
    sizes = [(f.get('width'), f.get('height'), f.get('pix_fmt'), f.get('sample_aspect_ratio')) for f in j['frames']]; turn = next((i for i, x in enumerate(sizes) if x != sizes[0]), None)
    if turn: sys.exit(f'{path}: the picture changes size, pixel format or pixel shape at frame {turn} ({sizes[0]} to {sizes[turn]}), so its frames cannot be numbered or drawn alike - write the file again in one format')
    s = j['streams'][0]; w, h = int(s['width']), int(s['height'])
    sar = s.get('sample_aspect_ratio') or '1:1'; a, _, b = sar.partition(':')
    if a.isdigit() and b.isdigit() and int(a) and int(b): w = round(w * int(a) / int(b))
    rot = next((abs(int(float(d['rotation']))) for d in s.get('side_data_list', []) if 'rotation' in d), 0)
    if rot in (90, 270): w, h = h, w
    t0 = float((j.get('format') or {}).get('start_time') or 0)
    try: t = [float(f['best_effort_timestamp_time']) - t0 for f in j['frames']]
    except (KeyError, ValueError): sys.exit(f'{path}: a frame carries no time, so its frames cannot be named')
    drop = next((i for i, (x, y) in enumerate(zip(t, t[1:]), 1) if y <= x), None)
    if drop: sys.exit(f'{path}: the frame times go back at frame {drop} ({t[drop - 1]:.3f} to {t[drop]:.3f} s), so no time names one frame - write the file again with one clock')
    try: last = float(j['frames'][-1].get('duration_time') or j['frames'][-1].get('pkt_duration_time') or 0)
    except ValueError: last = 0.0
    return w, h, t, last or (float(np.median(np.diff(t))) if len(t) > 1 else 0.04)


def decode(path, i0, i1, scale, pix='gray'):
    """the file's own frames i0..i1 (counted in decode order, none repeated or dropped), scaled; stops the run when ffmpeg reports
    an error, a corrupt frame (a mere warning there) or hands over fewer than asked"""
    W, H = scale[:2]; n = W * H * (3 if pix == 'rgb24' else 1); got = 0
    with tempfile.TemporaryFile() as err:
        p = subprocess.Popen(['ffmpeg', '-v', 'warning', '-i', path, '-map', '0:v:0', '-fps_mode', 'passthrough', '-vf',
                              f"select='between(n,{i0},{i1})',scale={W}:{H}{scale[2]},setsar=1,format={pix}", '-frames:v', str(i1 - i0 + 1), '-f', 'rawvideo', '-'],
                             stdout=subprocess.PIPE, stderr=err)
        try:
            while got < i1 - i0 + 1:
                b = p.stdout.read(n)
                if len(b) < n: break
                got += 1; yield np.frombuffer(b, np.uint8).reshape((H, W, 3) if pix == 'rgb24' else (H, W))
            rc = p.wait(); err.seek(0); log = err.read().decode(errors='replace').strip()
            if got < i1 - i0 + 1 or rc or 'corrupt decoded frame' in log: sys.exit(f'{path} does not decode cleanly: {got} of {i1 - i0 + 1} frames came: {log[-200:]}')
        finally:
            p.stdout.close(); p.wait()


def fit(w, h, long_side):
    k = long_side / max(w, h); return max(2, round(w * k / 2) * 2), max(2, round(h * k / 2) * 2)


def grid(w, h): return (12, 8) if w > h * 1.15 else ((8, 12) if h > w * 1.15 else (10, 10))


def block_max(a, b, gx, gy):
    """the mean |change| of the most-changed block, 0–1"""
    H, W = a.shape; d = np.abs(a.astype(np.float32) - b.astype(np.float32))
    ys, xs = [j * H // gy for j in range(gy)], [i * W // gx for i in range(gx)]
    t = np.add.reduceat(np.add.reduceat(d, ys, 0), xs, 1)
    n = np.outer(np.diff(ys + [H]), np.diff(xs + [W]))
    return float((t / n).max()) / 255


def speeds(T, gx, gy):
    """speed[i] = the change from frame i−1 to frame i; speed[0] = 0"""
    return np.array([0.0] + [block_max(T[i], T[i - 1], gx, gy) for i in range(1, len(T))])


def cut_frames(S, thr=0.12, ratio=3.0, win=12, merge=4):
    """qc_seed.py's cut read, on the thumb it uses (48 × 27, grey): a cut stands alone, sustained motion does not"""
    d = np.array([float(np.abs(S[i].astype(np.float32) - S[i - 1]).mean()) / 255 for i in range(1, len(S))]); out = []
    for i, v in enumerate(d):
        nb = np.concatenate([d[max(0, i - win):i], d[i + 1:i + 1 + win]])
        if v > thr and v > ratio * (float(np.median(nb)) if len(nb) else 0.0) and (not out or i + 1 - out[-1] > merge): out.append(i + 1)
    return out


def moves(sp, a, z, t, thr):
    """[(first changed frame, last changed frame)] inside the shot [a, z): changes within HOLD_S of each other are one move"""
    out = []
    for i in (i for i in range(a + 1, z) if sp[i] > thr):
        if out and t[i] - t[out[-1][1]] <= HOLD_S + 0.02: out[-1][1] = i
        else: out.append([i, i])
    return [tuple(m) for m in out]


def keys(T, sp, a, z, t, thr, cover, cap, gx, gy):
    """({frame: role}, the moves, the cover left) for the shot [a, z)"""
    pull = (np.array(t[a:z]) - t[a]) * PULL_S; step = float(np.median(np.diff(t[a:z]))) if z - a > 1 else 0.04
    far = lambda k: np.array([block_max(T[f], T[k], gx, gy) for f in range(a, z)])                       # how unlike frame k every frame is
    like = far(a); away = like + pull                                                                   # away = to the nearest kept frame, time counted in
    if like.max() <= min(HELD, cover): return {a: 'first'}, [], float(like.max())

    def keep(f, role):
        nonlocal like, away
        d = far(f); like = np.minimum(like, d); away = np.minimum(away, d + np.abs(pull - pull[f - a])); out[f] = role
    K = {}

    def add(f, role, peak):
        f = min(max(a, f), z - 1); w = IMPORTANCE[role] * peak
        if f not in K or w > K[f][1]: K[f] = (role, w)
    hold = max(1, int(round(HOLD_S / step))); ms = moves(sp, a, z, t, thr)
    for i, j in ms:
        peak = float(sp[i:j + 1].max()); add(i - 1, 'rest', peak); add(j, 'settle', peak)
        held = np.array([sp[max(i, k - hold):min(j, k + hold) + 1].max() for k in range(i, j + 1)])     # on twos: the zeros between are no dip
        n = len(held); near = max(2, hold); k = 1
        while k < n - 1:
            e = k
            while e < n - 1 and held[e + 1] == held[k]: e += 1                                         # a flat bottom is one dip
            left, right = held[:k].max(), held[e + 1:].max() if e + 1 < n else 0.0
            if held[k] < 0.6 * min(left, right) and held[k] <= held[max(0, k - near):min(n, e + near + 1)].min():
                add(i + (k + e) // 2, 'turn', peak)
            k = e + 1
    out = {a: 'first' + (f' · {K[a][0]}' if a in K else '')}
    if z - 1 > a: keep(z - 1, 'last' + (f' · {K[z - 1][0]}' if z - 1 in K else ''))
    for f in sorted((f for f in K if f not in out), key=lambda f: -K[f][1]):                            # the biggest moves first; a pose already shown is skipped
        if len(out) >= max(2, cap * 2 // 3): break
        if like[f - a] > cover / 2: keep(f, K[f][0])
    while len(out) < min(cap, z - a) and away.max() > cover: keep(a + int(np.argmax(away)), 'between')
    return dict(sorted(out.items())), ms, float(like.max())


def window(t, end, t0, t1):
    """the frames that start in [t0, t1): a bound rounded to the millisecond still means its own frame, unless
    the next one is nearer, or the end of the file is"""
    first = lambda b: next((i for i, x in enumerate(t) if x >= b or (b - x <= MS and b - x < abs((t + [end])[i + 1] - b))), len(t)); return list(range(first(t0), first(t1)))


def analyse(path, a):
    w, h, t, last = probe(path); t0, t1 = a.t0 or 0.0, a.t1 if a.t1 is not None else float('inf')
    inside = window(t, t[-1] + last, t0, t1)
    if not inside: sys.exit(f'no frame of {path} between {t0:g} and {t1:g} s (the file runs to {t[-1]:.2f} s)')
    if len(inside) > MAX_FRAMES: sys.exit(f'{len(inside)} frames is more than one read takes ({MAX_FRAMES}): pass --from and --to')
    if a.every:   # each frame of a short window and its change from the frame before it, which is read too when the window has one
        if len(inside) > 120: sys.exit(f'--every lays out {len(inside)} frames: narrow --from and --to to 120 or fewer')
        i0, i1 = inside[0], inside[-1]; k0 = max(0, i0 - 1); gx, gy = grid(w, h); W, H = (max(x, 2 * g) for x, g in zip(fit(w, h, 192), (gx, gy))); sp = speeds(list(decode(path, k0, i1, (W, H, ':flags=area'))), gx, gy)
        return {'video': path, 'frames': len(inside), 'first_frame': i0, 'last_frame': i1, 'width': w, 'height': h, 'from_s': round(t[i0], 6), 'to_s': round(t[i1 + 1] if i1 + 1 < len(t) else t[i1] + last, 6),   # to_s is where the next frame starts
                'every': [{'frame': i, 't_s': round(t[i], 6), 'change': round(float(sp[i - k0]), 4) if i else None, 'role': f'{sp[i - k0]:.3f}' if i else 'no frame before'} for i in inside]}
    i0, i1 = inside[0], inside[-1]; tail = min(t1, t[i1 + 1] if i1 + 1 < len(t) else t[i1] + last); t = t[i0:i1 + 1]; gx, gy = grid(w, h); W, H = (max(x, 2 * g) for x, g in zip(fit(w, h, 192), (gx, gy)))   # a ribbon still gets two pixels a block
    T = list(decode(path, i0, i1, (W, H, ':flags=area'))); sp = speeds(T, gx, gy)
    if a.cuts is None: cuts = cut_frames(list(decode(path, i0, i1, (48, 27, ''))))
    elif a.cuts == 'none': cuts = []
    else:
        try: at = [t[int(c[1:]) - i0] if c[0] == 'f' and 0 < int(c[1:]) - i0 < len(t) else -1.0 if c[0] == 'f' else float(c) for c in (x.strip() or 'empty' for x in a.cuts.split(','))]
        except ValueError: sys.exit(f'--cuts takes seconds or frame numbers, 16.55,f526 or none: {a.cuts!r}')
        bad = [c for c in at if not t[0] < c <= t[-1] + MS]
        if bad: sys.exit(f'--cuts outside the frames read ({t[0]:.3f}–{t[-1]:.3f} s): {bad}')
        cuts = sorted({min(range(len(t)), key=lambda i: abs(t[i] - c)) for c in at} - {0})
    edge = [0] + cuts + [len(T)]; shots = []
    for s, (x, z) in enumerate(zip(edge, edge[1:]), 1):
        k, ms, left = keys(T, sp, x, z, t, a.moving, a.cover, a.max, gx, gy); body = sp[x + 1:z]
        shots.append({'shot': s, 'from_s': round(t[x], 3), 'to_s': round(t[z] if z < len(t) else tail, 3), 'moves': len(ms),
                      'moving_share': round(sum(j - i + 1 for i, j in ms) / max(1, z - x - 1), 2),
                      'floor': round(float(np.percentile(body, 10)), 4) if len(body) else 0.0,
                      'peak': round(float(body.max()), 4) if len(body) else 0.0,
                      'cover': round(left, 3), 'keys': [{'frame': i0 + f, 't_s': round(t[f], 3), 'role': r} for f, r in k.items()]})
    return {'video': path, 'frames': len(T), 'first_frame': i0, 'last_frame': i1, 'width': w, 'height': h, 'shots': shots}


def sheet(path, R, a, out):
    """the key frames as JPEG pages, a new shot on a new row; returns [(file, size)]"""
    from PIL import Image, ImageDraw, ImageFont
    W, H = fit(R['width'], R['height'], a.width * max(1, R['height'] / R['width']))
    k = (4000 - 12) / (H + max(18, W / 11) + 2)
    if k < 1: W, H = int(W * k / 2) * 2, int(H * k / 2) * 2   # one tile and its label always fit a page
    try: font = ImageFont.load_default(size=max(12, W // 16))
    except TypeError: font = ImageFont.load_default()
    lab = max(18, W // 11); cols = max(1, min(8, 1920 // (W + 6))); rows = [(s['shot'], s['keys'][i:i + cols]) for s in R.get('shots') or [{'shot': 1, 'keys': R['every']}] for i in range(0, len(s['keys']), cols)]
    per = max(1, (4000 - 6) // (H + lab + 6)); stem, ext = os.path.splitext(out); done = []
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    for f in [out, *(f'{stem}-p{n + 1}{ext}' for n in range(1, -(-len(rows) // per)))]:   # every page, before the first is written
        if os.path.exists(f) and os.path.samefile(f, path): sys.exit(f'{f} is the video itself: give the sheet another name')
    place = {}                                                                                         # frame → where it goes; a frame is on the sheet once
    for r, (shot, ks) in enumerate(rows):
        for x, k in enumerate(ks): place[k['frame']] = (r // per, r % per, x, shot, k)
    page, im = None, None

    def flush():
        if im is None: return
        f = out if not page else f'{stem}-p{page + 1}{ext}'; im.save(f, quality=85); done.append((f, im.size))
    for i, px in enumerate(decode(path, R['first_frame'], R['last_frame'], (W, H, ':flags=area'), 'rgb24'), R['first_frame']):   # in time order, so one page is open at a time
        if i not in place: continue
        g, y, x, shot, k = place[i]
        if g != page:
            flush(); page = g; im = Image.new('RGB', (cols * (W + 6) + 6, len(rows[g * per:(g + 1) * per]) * (H + lab + 6) + 6), (18, 18, 18)); d = ImageDraw.Draw(im)
        at = (6 + x * (W + 6), 6 + y * (H + lab + 6)); im.paste(Image.fromarray(px), (at[0], at[1] + lab))
        full = [f'{shot}', f"f{k['frame']}", f"{k['t_s']:.3f}s", k['role']]; label = next((x for x in ('  '.join(full[:n]) for n in (4, 3)) if d.textlength(x, font=font) <= W), full[1])   # a narrow tile names its frame, the table has the rest
        long_ = int(d.textlength(label, font=font)) + 4; tag = Image.new('RGB', (max(W, long_), lab), (18, 18, 18)); ImageDraw.Draw(tag).text((2, 1), label, fill=(235, 235, 235), font=font)
        im.paste(tag if long_ <= W else tag.resize((W, lab)), at)   # drawn on its own strip and squeezed to the tile when it must be: whole, and never into the next one
    flush()
    return done


def report(R):
    if 'every' in R:
        print(f"{R['video']}: every frame from {R['from_s']:.4f} to {R['to_s']:.4f} s, with its change from the one before\n  " + ' | '.join(f"f{k['frame']} {k['t_s']:.4f} {k['role']}" for k in R['every'])); return
    print(f"{R['video']}: {R['frames']} frames · {len(R['shots'])} shot(s)")
    for s in R['shots']:
        print(f"  shot {s['shot']}  {s['from_s']:.3f}–{s['to_s']:.3f} s · {s['moves']} move(s), moving {s['moving_share']:.0%} · speed floor {s['floor']:.3f}, peak {s['peak']:.3f} · cover {s['cover']:.3f} · "
              + ' | '.join(f"f{k['frame']} {k['t_s']:.3f} {k['role']}" for k in s['keys']))


def parser():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('video', nargs='?'); ap.add_argument('--out', help='the sheet (JPEG); without it only the table prints')
    ap.add_argument('--from', dest='t0', type=float); ap.add_argument('--to', dest='t1', type=float)
    ap.add_argument('--cuts', default=None); ap.add_argument('--max', type=int, default=12, help='key frames per shot at most')
    ap.add_argument('--moving', type=float, default=0.025)
    ap.add_argument('--cover', type=float, default=0.08, help='add frames until every frame is within this block change (0–1) of a kept one')
    ap.add_argument('--every', action='store_true', help='every frame of the window, its change from the one before as the label')
    ap.add_argument('--width', type=int, default=270, help='tile width'); ap.add_argument('--json'); ap.add_argument('--selftest', action='store_true')
    return ap


def selftest():
    """Known answers on drawn clips: a box that rests, travels, reverses and rests again; the same on twos; a hold; a cut; a slow slide."""
    ap = parser(); res = []
    with tempfile.TemporaryDirectory() as d:
        def clip(name, pos, bg=lambda i: 40, W=320, H=180):
            p = os.path.join(d, name); pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', f'{W}x{H}', '-r', '24', '-i', '-',
                                                             '-c:v', 'libx264', '-crf', '8', '-pix_fmt', 'yuv420p', p], stdin=subprocess.PIPE)
            for i, x in enumerate(pos):
                f = np.full((H, W), bg(i), np.uint8); x = int(round(x)); f[60:120, x:x + 60] = 220; pr.stdin.write(f.tobytes())
            pr.stdin.close(); pr.wait(); return p
        go = lambda p, *o: analyse(p, ap.parse_args([p, *o]))
        role = lambda R, r, s=0: [k['frame'] for k in R['shots'][s]['keys'] if r in k['role']]
        near = lambda got, want, tol=1: len(got) == len(want) and all(abs(g - w) <= tol for g, w in zip(got, want))
        # three poses with a rest between: rest 0–23, travel, rest 35–47, travel, rest 59–71 — each pose shown once, a repeat skipped
        R0 = go(clip('poses.mp4', [20] * 24 + [20 + 8 * (k + 1) for k in range(12)] + [116] * 12 + [116 + 10 * (k + 1) for k in range(12)] + [236] * 12)); f0 = [k['frame'] for k in R0['shots'][0]['keys']]
        res.append((f"each of three rest poses is shown: {f0} (want one in 0–23, 35–47 and 59–71)", all(any(a_ <= f <= b_ for f in f0) for a_, b_ in ((0, 23), (35, 47), (59, 71)))))
        # rest 0–23, right 24–35, eased to a stop at 36 and back 37–48, rest to 71: the rests repeat frame 0, so only the turn is new
        ease = [20 + 120 * np.sin(np.pi * k / 24) for k in range(25)]; pos = [20] * 24 + ease[1:] + [20] * 24
        R = go(clip('turn.mp4', pos)); got = role(R, 'turn')
        res.append((f'the turn of a there-and-back move is found: {got} (want [35] ± 2)', near(got, [35], 2)))
        line = [20] * 12 + [20 + 5 * (k - k % 2) for k in range(36)] + [190] * 12; R2 = go(clip('twos.mp4', line))
        res.append((f"a travel drawn on twos is one move with no turn: {R2['shots'][0]['moves']}, {role(R2, 'turn')}", R2['shots'][0]['moves'] == 1 and not role(R2, 'turn')))
        R2b = go(clip('twosturn.mp4', [pos[i - i % 2] for i in range(len(pos))])); f2 = [k['frame'] for k in R2b['shots'][0]['keys']]   # the drawing rests four frames at the extreme
        res.append((f'the extreme of a there-and-back drawn on twos is among the key frames: {f2} (want one of 34–37)', any(34 <= f <= 37 for f in f2)))
        R3 = go(clip('hold.mp4', [40] * 48)); res.append((f"a held picture gives its first frame only: {R3['shots'][0]['keys']}", [k['frame'] for k in R3['shots'][0]['keys']] == [0]))
        R4 = go(clip('cut.mp4', [40] * 24 + [200] * 24, bg=lambda i: 40 if i < 24 else 200))
        res.append((f"a hard cut splits the clip at 1.0 s: {[s['from_s'] for s in R4['shots']]}", [s['from_s'] for s in R4['shots']] == [0.0, 1.0]))
        slow = clip('slow.mp4', [20 + i * 0.5 for i in range(240)]); R5 = go(slow, '--moving', '0.2')
        res.append((f"a slide no single frame shows still gets frames: {role(R5, 'between')}, cover {R5['shots'][0]['cover']}",
                    R5['shots'][0]['moves'] == 0 and len(role(R5, 'between')) >= 3 and R5['shots'][0]['cover'] <= 0.4))
        busy = clip('busy.mp4', [20 + 100 * (1 - np.cos(i / 4)) for i in range(240)]); R6 = go(busy, '--max', '6'); f6 = [k['frame'] for k in R6['shots'][0]['keys']]
        res.append((f'--max 6 keeps six, both ends among them: {f6}', len(f6) == 6 and f6[0] == 0 and f6[-1] == 239))
        R7 = go(busy, '--from', '2', '--to', '4'); t7 = [k['t_s'] for k in R7['shots'][0]['keys']]
        res.append((f"a window reads in the clip's own seconds: {t7[0]}–{t7[-1]}, {R7['frames']} frames", t7[0] == 2.0 and abs(t7[-1] - (4 - 1 / 24)) < 0.002 and R7['frames'] == 48))
        # which frame is it really: each frame's grey names it, and the sheet's tiles are read back
        def ramp(name, *o, src='24'):
            p = os.path.join(d, name); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=c=black:s=320x180:r={src}:d=2', '-vf', "geq=lum='20+3*N':cb=128:cr=128", '-c:v', 'libx264', '-crf', '4', *o, p], check=True); return p

        def tiles(p, *o):
            from PIL import Image
            R_ = go(p, '--cuts', 'none', *o); g = os.path.join(d, 'g.png'); sheet(p, R_, ap.parse_args([p, *o]), g); im = np.asarray(Image.open(g).convert('L'), float); W_ = 270; lab_ = max(18, W_ // 11)
            K_ = R_['shots'][0]['keys']; seen = [im[6 + lab_ + 60, 6 + i * (W_ + 6) + 130] for i in range(len(K_))]
            return [(k['frame'], k['t_s'], round((v * 219 / 255 + 16 - 20) / 3)) for k, v in zip(K_, seen)]
        for name, o, src, rate in (('w.mp4', ('--from', '0.1', '--to', '0.4', '--max', '4'), '24', 24), ('ntsc.mp4', ('--from', '1', '--max', '4'), '30000/1001', 30000 / 1001)):
            g_ = tiles(ramp(name, src=src), *o)
            res.append((f'{name}: the frame named, its time and the frame drawn agree: {g_}', all(abs(f / rate - s_) < 0.002 and abs(f - v) <= 1 for f, s_, v in g_) and g_[0][0] == (3 if rate == 24 else 30)))
        vfr = os.path.join(d, 'vfr.mp4'); flash = clip('flash.mp4', [20] * 48, bg=lambda i: 235 if i == 3 else 40)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', flash, '-vf', "select='lt(n,12)+gte(n,36)'", '-fps_mode', 'vfr', '-c:v', 'libx264', '-crf', '8', vfr], check=True)
        R8 = go(vfr, '--cuts', 'none'); f8 = [(k['frame'], k['t_s']) for k in R8['shots'][0]['keys']]
        res.append((f"a variable rate keeps every frame and its time: {R8['frames']} frames, {f8}", R8['frames'] == 24 and (3, 0.125) in f8 and f8[-1] == (23, round(47 / 24, 3))))
        hurt = os.path.join(d, 'hurt.mkv'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', busy, '-c', 'copy', hurt], check=True)
        b = bytearray(open(hurt, 'rb').read()); b[len(b) // 2:len(b) // 2 + 400] = bytes(400); open(hurt, 'wb').write(b)
        try: go(hurt); said = 'read it'
        except SystemExit as ex: said = str(ex)
        res.append((f'a damaged file is refused: {said[-70:]!r}', said != 'read it'))
        intra = os.path.join(d, 'intra.mov'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', busy, '-c:v', 'libx264', '-g', '1', '-crf', '8', intra], check=True)
        size, at = map(int, subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'packet=pos,size', '-of', 'csv=p=0', intra], capture_output=True, text=True).stdout.split()[31].split(','))
        with open(intra, 'r+b') as fh: fh.seek(at + size // 4); fh.write(b'\xff' * (size // 2))
        try: go(intra); said = 'read it'
        except SystemExit as ex: said = str(ex)
        res.append((f'one damaged picture is refused, though the decoder only warns: {said[-60:]!r}', said != 'read it'))
        Rw = go(vfr, '--cuts', 'none', '--to', '1.5'); sw = Rw['shots'][0]
        res.append((f"a window's last shot runs to the next frame or to --to: {sw['to_s']} s, last frame {Rw['last_frame']} (want 1.5, 11)", sw['to_s'] == 1.5 and Rw['last_frame'] == 11))
        try: go(intra, '--to', '0.5'); said = 'read it'
        except SystemExit as ex: said = str(ex)
        res.append((f'a window of a damaged file is refused too: {said[-40:]!r}', said != 'read it'))
        for n_ in ('p1.ts', 'p2.ts'): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', busy, '-t', '2', '-c:v', 'libx264', '-bf', '0', os.path.join(d, n_)], check=True)
        raw = os.path.join(d, 'raw.ts'); open(raw, 'wb').write(b''.join(open(os.path.join(d, n_), 'rb').read() for n_ in ('p1.ts', 'p2.ts')))
        try: R_ = go(raw, '--to', '0.5'); said = f"read {R_['frames']} frames"
        except SystemExit as ex: said = str(ex)
        res.append((f'two streams joined raw are refused: {said[-90:]!r}', 'go back' in said or 'cleanly' in said))
        for n_, s_, c_, f_, a_ in (('s1.ts', '320x180', 'black', 'yuv420p', '16/15'), ('s2.ts', '640x360', 'white', 'yuv420p', '16/15'), ('s3.ts', '320x180', 'white', 'yuv420p10le', '16/15'), ('s4.ts', '320x180', 'white', 'yuv420p', '64/45')): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=c={c_}:s={s_}:r=24:d=1,setsar={a_}', '-c:v', 'libx264', '-bf', '0', '-pix_fmt', f_, '-bsf:v', 'dump_extra', '-output_ts_offset', '0' if n_ == 's1.ts' else '1', '-muxdelay', '0', '-muxpreload', '0', os.path.join(d, n_)], check=True)
        for n_, what in (('s2.ts', 'size'), ('s3.ts', 'pixel format'), ('s4.ts', 'pixel shape')):
            two_ = os.path.join(d, 'joined.ts'); open(two_, 'wb').write(b''.join(open(os.path.join(d, x_), 'rb').read() for x_ in ('s1.ts', n_)))
            try: go(two_); said = 'read it'
            except SystemExit as ex: said = str(ex)
            res.append((f'a picture that changes {what} is refused: {said[-120:]!r}', 'changes size' in said))
        J_ = go(clip('join.mp4', [40] * 24 + [200, 200] + [200 - 4 * k for k in range(1, 23)], bg=lambda i: 70 if i < 24 else 90), '--from', '0.9', '--to', '1.1', '--every')['every']; top = max(J_, key=lambda k: k['change'])
        res.append((f"--every shows each frame of a window, and the join is the one that changes most: {[k['frame'] for k in J_]}, {top['frame']} at {top['t_s']} s", [k['frame'] for k in J_] == [22, 23, 24, 25, 26] and (top['frame'], top['t_s']) == (24, 1.0)))
        E_ = [go(os.path.join(d, 'join.mp4'), *o)['every'][0] for o in (('--from', '1.0', '--to', '1.1', '--every'), ('--to', '0.1', '--every'))]
        res.append((f'the first frame of a window has its change too, frame 0 has none: {[(k["frame"], k["change"]) for k in E_]}', E_[0]['change'] == float(top['change']) and E_[1]['change'] is None))
        N_ = go(os.path.join(d, 'join.mp4'), '--from', '0.9', '--to', '1.5', '--cuts', 'f24')['shots']; res.append((f"a join given by its frame: {[(s['from_s'], s['to_s']) for s in N_]}", [s['from_s'] for s in N_] == [0.917, 1.0]))
        W_ = go(os.path.join(d, 'join.mp4'), '--from', '1', '--to', '1.125', '--every'); again = go(os.path.join(d, 'join.mp4'), '--from', str(W_['from_s']), '--to', str(W_['to_s']), '--every')
        res.append((f"the bounds --every reports give the same frames again: {W_['from_s']}-{W_['to_s']}", [k['frame'] for k in again['every']] == [k['frame'] for k in W_['every']] == [24, 25, 26] and 'shots' not in W_))
        S_ = go(os.path.join(d, 'join.mp4'), '--cuts', 'f24, 1.5')['shots']
        said = ''
        for bad_ in ('f2x', '', ' ', 'f24, '):
            try: go(busy, '--cuts', bad_); said = f'read {bad_!r}'; break
            except SystemExit as ex: said = str(ex)
        res.append((f'joins with a space after the comma are read, malformed and empty ones are named: {len(S_)}, {said!r}', len(S_) == 3 and 'frame numbers' in said))
        try: go(busy, '--every'); said = 'laid out 240'
        except SystemExit as ex: said = str(ex)
        res.append((f'--every over 120 frames is refused: {said!r}', '120 or fewer' in said))
        near_ = [0.0, 0.042, 0.499, 0.5, 0.5004, 0.542]; got_ = [window(near_, 0.6, *x) for x in ((0.5, 9), (0.499, 0.5), (0, 0.5), (0.5004, 0.542))]
        res.append((f'frames a millisecond or less apart keep their bounds apart: {got_}', got_ == [[3, 4, 5], [2], [0, 1, 2], [4]] and window([0.49955, 0.50055, 0.6], 0.7, 0.5, 0.501) == [0] and window([0.499505, 0.500505], 0.6, 0.5, 0.501) == [0] and window([0.0, 0.0005, 0.001], 0.0015, 0.001, 0.0015) == [2] and window([0.0, 0.0005, 0.001], 0.0015, 0, 0.0015) == [0, 1, 2]))
        L_ = go(clip('cuts.mp4', [40] * 24 + [200] * 24 + [40] * 24, bg=lambda i: 200 if 24 <= i < 48 else 40), '--from', '0.9', '--to', '2.1'); sp_ = [(s['from_s'], s['to_s']) for s in L_['shots']]
        res.append((f'a window a tenth wider than its shot gives the shot by itself: {sp_}', (1.0, 2.0) in sp_ and len(sp_) == 3))
        rib = os.path.join(d, 'ribbon.mp4'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc2=s=1536x48:r=24:d=1', '-c:v', 'libx264', '-crf', '8', '-pix_fmt', 'yuv420p', rib], check=True); Rr = go(rib, '--cuts', 'none')['shots'][0]
        res.append((f"a ribbon 32 times as wide as high is measured: peak {Rr['peak']}, cover {Rr['cover']}", np.isfinite([Rr['peak'], Rr['cover'], Rr['floor']]).all() and Rr['peak'] > 0))
        ms = [(R_['first_frame'], R_['last_frame']) for R_ in (go(busy, '--from', '0.042', '--to', '0.125'), go(busy, '--from', '0.042', '--to', '0.083'))]
        res.append((f'bounds printed to the millisecond keep their own frames: {ms} (want [(1, 2), (1, 1)])', ms == [(1, 2), (1, 1)]))
        dim = go(clip('dim.mp4', [40] * 48, bg=lambda i: 120 if i < 24 else 122), '--cuts', 'none', '--cover', '0.001')['shots'][0]
        res.append((f"a cover under the held-picture floor is kept: {len(dim['keys'])} frames, cover {dim['cover']}", len(dim['keys']) > 1 and dim['cover'] <= 0.004))
        two = os.path.join(d, 'two.mp4'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', busy, '-i', slow, '-map', '0:v', '-map', '1:v', '-filter:v:1', 'scale=640:360', '-c:v', 'libx264', '-crf', '8', two], check=True)
        k2 = [[k['frame'] for k in go(x_, '--max', '6')['shots'][0]['keys']] for x_ in (busy, two)]
        res.append((f'only the first video stream is read: {k2[1]} (want {k2[0]})', k2[0] == k2[1]))
        R9 = go(clip('white.mp4', [20] * 48, bg=lambda i: 230 if 12 <= i <= 24 else 40), '--cuts', 'none', '--max', '2')
        res.append((f"--max 2 keeps two: {[k['frame'] for k in R9['shots'][0]['keys']]}", len(R9['shots'][0]['keys']) == 2))
        many = {'width': 320, 'height': 180, 'first_frame': 0, 'last_frame': 239, 'shots': [{'shot': i, 'keys': [{'frame': i, 't_s': i / 24, 'role': 'first'}]} for i in range(60)]}
        pg = sheet(busy, many, ap.parse_args([busy]), os.path.join(d, 'many.jpg'))
        res.append((f'sixty shots go on pages no taller than 4000 px: {[s_[1] for _, s_ in pg]}', len(pg) > 1 and all(s_[1] <= 4000 and os.path.exists(f_) for f_, s_ in pg)))
        tall = clip('tall.mp4', [20] * 12 + [100] * 12, W=180, H=320); a_ = ap.parse_args([tall, '--width', '2900']); pt = sheet(tall, analyse(tall, a_), a_, os.path.join(d, 'tall.jpg'))
        res.append((f'a tile wider than a page allows is drawn smaller: {pt[0][1]}', all(s_[1] <= 4000 for _, s_ in pt)))
        out = os.path.join(d, 'sheet.jpg'); size = sheet(busy, R6, ap.parse_args([busy]), out)[0][1]
        res.append((f'the sheet is written, one tile per key frame: {size}', os.path.getsize(out) > 5000 and size[0] >= 6 * 270))
        size, link = os.path.getsize(busy), os.path.join(d, 'link.json'); os.symlink(busy, link)
        rc_ = [subprocess.run([sys.executable, os.path.abspath(__file__), busy, *o], capture_output=True).returncode for o in (('--json', busy), ('--out', busy), ('--json', link))]
        os.symlink(tall, os.path.join(d, 'pages-p2.jpg')); was = os.path.getsize(tall)
        rc_.append(subprocess.run([sys.executable, os.path.abspath(__file__), tall, '--every', '--width', '2900', '--out', os.path.join(d, 'pages.jpg')], capture_output=True).returncode)
        res.append((f'an output, or a page of it, that is the video itself is refused and the video is left alone: {rc_}', rc_ == [2, 2, 2, 1] and os.path.getsize(tall) == was and not os.path.exists(os.path.join(d, 'pages.jpg')) and os.path.getsize(busy) == size))
    for t, ok in res: print(f"{'ok  ' if ok else 'FAIL'} {t}")
    good = all(ok for _, ok in res); print(f"SELFTEST {'PASS' if good else 'FAIL'} ({sum(ok for _, ok in res)}/{len(res)})"); return 0 if good else 1


def main():
    ap = parser(); a = ap.parse_args()
    if a.selftest: return selftest()
    if not a.video: ap.error('a video (or --selftest)')
    if not os.path.isfile(a.video): sys.exit(f'no file at {a.video}')
    if a.max < 2 or a.width < 32: ap.error('--max is 2 or more (a shot keeps its two ends), --width 32 or more')
    if a.every and a.cuts is not None: ap.error('--every shows a window as it is: --cuts belongs to the next run')
    if not 0 < a.moving < 1 or not 0 < a.cover < 1: ap.error('--moving and --cover lie between 0 and 1')
    for flag, f, ends in (('--out', a.out, ('.jpg', '.jpeg', '.png')), ('--json', a.json, ('.json',))):   # before the read: a slip here would write over the take
        if f and (not f.lower().endswith(ends) or os.path.exists(f) and os.path.samefile(f, a.video)): ap.error(f'{flag} {f}: name a {" or ".join(ends)} file that is not the video')
    R = analyse(a.video, a); report(R)
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as f: json.dump(R, f, indent=1)
        print(f'wrote {a.json}')
    if a.out:
        for f, size in sheet(a.video, R, a, a.out): print(f'wrote {f} ({size[0]}x{size[1]})')
        print('a survey: a verdict on a face, a hand or a named state is read at native size on every frame')
    print('MOTION-KEYS ok'); return 0


if __name__ == '__main__':
    sys.exit(main())
