ICON = {
 "back": '<path d="M14 5l-7 7 7 7"/>',
 "layers": '<path d="M12 4l8 4-8 4-8-4z"/><path d="M4 12l8 4 8-4"/><path d="M4 16l8 4 8-4"/>',
 "floors": '<rect x="6" y="3.5" width="12" height="17" rx="1"/><path d="M6 8h12M6 12h12M6 16h12"/>',
 "areas": '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M8 15v-5l2.5 3 2.5-3v5"/><path d="M15.5 9.5h2l-2 2.5h2"/>',
 "diagram": '<path d="M5 18c2-7 7-10 13-10"/><path d="M14 5l4 3-3.5 3.5"/>',
 "views": '<path d="M7 4h10v16l-5-3.5L7 20z"/>',
 "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2.5M12 19v2.5M2.5 12H5M19 12h2.5M5.3 5.3l1.8 1.8M16.9 16.9l1.8 1.8M5.3 18.7l1.8-1.8M16.9 7.1l1.8-1.8"/>',
 "section": '<path d="M4 15l8-4 8 4-8 4z"/><path d="M12 3v16" stroke-dasharray="2 2.5"/>',
 "site": '<path d="M9 4L4 6v14l5-2 6 2 5-2V4l-5 2z"/><path d="M9 4v14M15 6v14"/>',
 "export": '<path d="M12 15V4M8 8l4-4 4 4"/><path d="M6 12v7h12v-7"/>',
 "undo": '<path d="M9 7L5 11l4 4"/><path d="M5 11h9a5 5 0 010 10h-2"/>',
 "redo": '<path d="M15 7l4 4-4 4"/><path d="M19 11h-9a5 5 0 000 10h2"/>',
 "settings": '<path d="M5 7h14M5 12h14M5 17h14"/><circle cx="9" cy="7" r="1.8"/><circle cx="15" cy="12" r="1.8"/><circle cx="8" cy="17" r="1.8"/>',
 "plan": '<rect x="4" y="4" width="16" height="16" rx="1.5"/><path d="M4 12h9v8M13 4v4"/>',
 "eye": '<path d="M2.5 12s3.5-6 9.5-6 9.5 6 9.5 6-3.5 6-9.5 6-9.5-6-9.5-6z"/><circle cx="12" cy="12" r="2.5"/>',
 "plus": '<path d="M12 5v14M5 12h14"/>',
 "search": '<circle cx="11" cy="11" r="6"/><path d="M16 16l4 4"/>',
 "cube": '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M12 12l8-4.5M12 12L4 7.5M12 12v9"/>',
 "grid": '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M4 9.3h16M4 14.7h16M9.3 4v16M14.7 4v16" stroke-opacity="0.55"/>',
 "pencil": '<path d="M5 19l1-4L16 5l3 3L9 18z"/><path d="M14 7l3 3"/>',
}

def icon(name, size=22, sw=1.6, extra=""):
    if name in AICON:
        return f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true"{extra}>{AICON[name]}</svg>'
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"{extra}>{ICON[name]}</svg>')

def ibtn(name, label, active=False):
    st = ("background: {{accSoft}}; color: {{acc}};" if active else "background: transparent; color: {{ink}};")
    return (f'<button type="button" aria-label="{label}" style="width: 44px; height: 44px; border: 0; border-radius: 14px; '
            f'display: flex; align-items: center; justify-content: center; padding: 0; cursor: pointer; {st}">{icon(name, 24 if name in AICON else 22)}</button>')

PANEL = ("background: {{panel}}; border: 1px solid {{panelEdge}}; box-shadow: 0 10px 30px rgba(0,0,0,0.08), 0 1px 3px rgba(0,0,0,0.06); "
         "backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px);")

HEAD = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>TITLE</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
body{margin:0}
button{font:inherit}
</style>
</helmet>
'''

LOGIC = '''</x-dc>
<script type="text/x-dc" data-dc-script data-props='{"dark":{"editor":"boolean","default":false},"chrome":{"editor":"boolean","default":true},"areas":{"editor":"boolean","default":true},"panels":{"editor":"boolean","default":true},"grid":{"editor":"enum","options":["none","dots","lines"],"default":"dots"},"gridOpen":{"editor":"boolean","default":false},"gridOpacity":{"editor":"range","min":10,"max":100,"step":5,"default":60},"gridSpacing":{"editor":"enum","options":[0.5,1,2,5],"default":1},"$preview":{"width":1366,"height":1024}}'>
class Component extends DCLogic {
  renderVals() {
    const dark = this.props.dark ?? false;
    const st = this.state || {};
    const chrome = st.chrome !== undefined ? st.chrome : (this.props.chrome ?? true);
    const areasOpen = st.areasOpen !== undefined ? st.areasOpen : (this.props.areas ?? true);
    const viewsOpen = st.viewsOpen !== undefined ? st.viewsOpen : (this.props.panels ?? true);
    const sheetsOpen = st.sheetsOpen !== undefined ? st.sheetsOpen : (this.props.panels ?? true);
    const winOpen = st.winOpen !== undefined ? st.winOpen : (this.props.panels ?? true);
    const grid = st.grid || this.props.grid || 'dots';
    const gridOpen = st.gridOpen !== undefined ? st.gridOpen : (this.props.gridOpen ?? false);
    const gop = st.gop !== undefined ? st.gop : (this.props.gridOpacity ?? 60);
    const gsp = st.gsp !== undefined ? st.gsp : (this.props.gridSpacing ?? 1);
    const px = Math.max(6, Math.min(240, Math.round(gsp * 24)));
    const ga = (gop / 100) * (dark ? 0.16 : 0.22);
    const gc = dark ? `rgba(255,255,255,${ga})` : `rgba(40,35,25,${ga})`;
    const gridImage = grid === 'dots' ? `radial-gradient(circle, ${gc} 1px, transparent 1.4px)`
      : grid === 'lines' ? `linear-gradient(to right, ${gc} 1px, transparent 1px), linear-gradient(to bottom, ${gc} 1px, transparent 1px)` : 'none';
    const segOn = 'border: 0; border-radius: 10px; padding: 8px 0; flex: 1; font-size: 13px; font-weight: 600; cursor: pointer; background: ' + (dark ? '#3A3A3F' : '#FFFFFF') + '; color: ' + (dark ? '#ECEAE5' : '#1D1D1F') + '; box-shadow: 0 1px 3px rgba(0,0,0,0.12)';
    const segOff = 'border: 0; border-radius: 10px; padding: 8px 0; flex: 1; font-size: 13px; font-weight: 500; cursor: pointer; background: transparent; color: ' + (dark ? '#A3A19B' : '#6B6860');
    const acc = dark ? '#F2F1ED' : '#1D1D1F';
    const rgb = dark ? '242,241,237' : '29,29,31';
    return {
      acc,
      accSoft: `rgba(${rgb},${dark ? 0.18 : 0.08})`,
      accTint: `rgba(${rgb},${dark ? 0.12 : 0.05})`,
      onAcc: dark ? '#1C1C1E' : '#FFFFFF',
      chrome, hidden: !chrome, areasOpen, areasClosed: !areasOpen,
      toggle: (e) => { if (e && e.target && e.target.closest && e.target.closest('[data-panel]')) return; this.setState({ chrome: !chrome }); },
      showMenus: () => this.setState({ chrome: true }),
      toggleAreas: () => this.setState({ areasOpen: !areasOpen }),
      viewsOpen, viewsClosed: !viewsOpen, toggleViews: () => this.setState({ viewsOpen: !viewsOpen }),
      sheetsOpen, sheetsClosed: !sheetsOpen, toggleSheets: () => this.setState({ sheetsOpen: !sheetsOpen }),
      winOpen, winClosed: !winOpen, toggleWin: () => this.setState({ winOpen: !winOpen }),
      gridImage, gridOpen, gridClosed: !gridOpen, gop: gop + '%',
      toggleGrid: () => this.setState({ gridOpen: !gridOpen }),
      setNone: () => this.setState({ grid: 'none' }), setDots: () => this.setState({ grid: 'dots' }), setLines: () => this.setState({ grid: 'lines' }),
      sNone: grid === 'none' ? segOn : segOff, sDots: grid === 'dots' ? segOn : segOff, sLines: grid === 'lines' ? segOn : segOff,
      setOp: (e) => this.setState({ gop: Number(e && e.target ? e.target.value : gop) }),
      gopNum: gop,
      gridSize: `${px}px ${px}px`, gspNum: gsp,
      setSp: (e) => { const v = parseFloat(e && e.target ? e.target.value : ''); if (v > 0) this.setState({ gsp: v }); }, gspLabel: `Spacing ${gsp} m`,
      sp05: () => this.setState({ gsp: 0.5 }), sp1: () => this.setState({ gsp: 1 }), sp2: () => this.setState({ gsp: 2 }), sp5: () => this.setState({ gsp: 5 }),
      s05: gsp === 0.5 ? segOn : segOff, s1: gsp === 1 ? segOn : segOff, s2: gsp === 2 ? segOn : segOff, s5: gsp === 5 ? segOn : segOff,
      gBody: dark ? '#6E727A' : '#C3C6CC',
      gCap: dark ? '#575A61' : '#9EA2AA',
      gMetal: dark ? '#9A9EA6' : '#6F737B',
      gTip: dark ? '#F2F1ED' : '#232427',
      gLight: dark ? '#4A4D53' : '#E2E4E8',
      gWhite: dark ? '#8E9198' : '#FFFFFF',
      dark, light: !dark,
      bg: dark ? '#17171A' : '#F6F4EF',
      dot: dark ? 'rgba(255,255,255,0.09)' : 'rgba(40,35,25,0.13)',
      ink: dark ? '#ECEAE5' : '#1D1D1F',
      sub: dark ? '#A3A19B' : '#6B6860',
      panel: dark ? 'rgba(40,40,44,0.82)' : 'rgba(255,255,255,0.80)',
      panelEdge: dark ? 'rgba(255,255,255,0.08)' : 'rgba(0,0,0,0.05)',
      hair: dark ? 'rgba(255,255,255,0.10)' : 'rgba(0,0,0,0.07)',
      tone: dark ? 'rgba(120,170,120,0.30)' : 'rgba(110,160,110,0.30)',
    };
  }
}
</script>
</body>
</html>
'''

def tray(active="fineliner"):
    """Tool tray on the right, drawn tools pointing left (our own drawings)."""
    ink = "#1D1D1F"
    tools = []
    def pen(name, label, tipcol, capcol, tip="fine"):
        if tip == "fine":
            t = '<path d="M14 20L2 22.5 14 25z" fill="#2A2A2A"/><rect x="14" y="17" width="10" height="11" rx="2" fill="#3A3A3A"/>'
        elif tip == "pencil":
            t = '<path d="M16 15L1 22.5 16 30z" fill="#E8D3B0"/><path d="M5.5 20.3L1 22.5l4.5 2.2z" fill="#4A4A4A"/>'
        elif tip == "marker":
            t = '<path d="M8 17l-6 3v6l6 1z" fill="TIP"/><rect x="8" y="15" width="14" height="14" rx="3" fill="#2E2E2E"/>'.replace("TIP", tipcol)
        elif tip == "tone":
            t = '<path d="M10 14L1 16v13l9 2z" fill="TIP"/><rect x="10" y="13" width="12" height="19" rx="3" fill="#2E2E2E"/>'.replace("TIP", tipcol)
        body = f'<rect x="22" y="13" width="70" height="19" rx="6" fill="{ink}"/><rect x="84" y="13" width="14" height="19" rx="4" fill="{capcol}"/>'
        return (name, label, f'<svg width="100" height="45" viewBox="0 0 100 45" aria-hidden="true">{t}{body}</svg>')
    tools.append(("ruler", "Ruler", '<svg width="100" height="45" viewBox="0 0 100 45" aria-hidden="true"><rect x="4" y="10" width="96" height="24" rx="3" fill="#2B2B2D"/><path d="M10 10v6M16 10v4M22 10v4M28 10v6M34 10v4M40 10v4M46 10v6M52 10v4M58 10v4M64 10v6M70 10v4M76 10v4M82 10v6M88 10v4M94 10v4" stroke="#EDEDED" stroke-width="1"/></svg>'))
    tools.append(("protractor", "Protractor", '<svg width="100" height="45" viewBox="0 0 100 45" aria-hidden="true"><path d="M30 38a34 34 0 0168 0z" fill="#2B2B2D"/><path d="M64 38m-24 0a24 24 0 0148 0" fill="none" stroke="#EDEDED" stroke-width="1" stroke-dasharray="2 3"/><circle cx="64" cy="38" r="2" fill="#EDEDED"/></svg>'))
    tools.append(pen("fineliner", "Fineliner", "", "#4A4A4A", "fine"))
    tools.append(pen("pencil", "Pencil", "", "#B9A27A", "pencil"))
    tools.append(pen("marker", "Marker", "#8F8F8F", "#8F8F8F", "marker"))
    tools.append(pen("tone", "Tone", "#8DBB8A", "#8DBB8A", "tone"))
    tools.append(("eraser", "Eraser", '<svg width="100" height="45" viewBox="0 0 100 45" aria-hidden="true"><rect x="6" y="12" width="26" height="21" rx="5" fill="#E9E7E2"/><rect x="28" y="12" width="70" height="21" rx="6" fill="#1D1D1F"/></svg>'))
    tools.append(("lasso", "Lasso", '<svg width="100" height="45" viewBox="0 0 100 45" aria-hidden="true"><rect x="22" y="9" width="78" height="27" rx="8" fill="#1D1D1F"/><path d="M48 16c10-4 24-2 24 5s-16 8-24 4c-5-2-5-7 0-9z" fill="none" stroke="#EDEDED" stroke-width="1.6" stroke-dasharray="3 2.5"/></svg>'))
    tools.append(("text", "Text and dimensions", '<svg width="100" height="45" viewBox="0 0 100 45" aria-hidden="true"><rect x="22" y="9" width="78" height="27" rx="8" fill="#1D1D1F"/><text x="38" y="29" font-family="Inter, -apple-system, sans-serif" font-size="17" font-weight="600" fill="#F2F2F2">Aa</text></svg>'))
    rows = []
    for key, label, svg in tools:
        shift = "-18px" if key == active else "0px"
        ring = ""
        rows.append(f'<button type="button" aria-label="{label}" style="border: 0; background: transparent; padding: 0; height: 52px; display: flex; align-items: center; justify-content: flex-end; transform: translateX({shift}); cursor: pointer">{svg}</button>')
    return "\n".join(rows)

MARK = '<svg width="26" height="26" viewBox="0 0 180 180" aria-hidden="true"><path d="M28 128H152" stroke="currentColor" stroke-width="10" stroke-linecap="round"/><path d="M66 128V66l26-10 24 10v62M66 66l26 9 24-9M92 75v53" fill="none" stroke="currentColor" stroke-width="9" stroke-linejoin="round"/></svg>'

def hint():
    return ('<sc-if value="{{hidden}}" hint-placeholder-val="{{ false }}">'
            '<button type="button" data-panel="1" aria-label="Show menus" onClick="{{showMenus}}" style="position: absolute; left: 24px; top: 22px; width: 52px; height: 52px; border-radius: 26px; border: 0; padding: 0; display: flex; align-items: center; justify-content: center; cursor: pointer; color: {{ink}}; ' + PANEL + '">' + MARK + '</button></sc-if>')

import re as _re
def mark_panels(html):
    # every absolutely positioned chrome element can be tapped without hiding the menus
    return _re.sub(r'<(div|button) style="position: absolute; (left|right): ', lambda m: f'<{m.group(1)} data-panel="1" style="position: absolute; {m.group(2)}: ', html)

def grid_pop(left):
    return (f'<sc-if value="{{{{gridOpen}}}}" hint-placeholder-val="{{{{ false }}}}">'
            f'<div style="position: absolute; left: {left}px; top: 84px; width: 280px; box-sizing: border-box; border-radius: 20px; padding: 14px; display: flex; flex-direction: column; gap: 12px; {PANEL}">'
            '<div style="display: flex; justify-content: space-between; align-items: baseline"><span style="font-size: 13px; font-weight: 600">Canvas grid</span><span style="font-size: 12px; color: {{sub}}">{{gspLabel}}</span></div>'
            '<div style="display: flex; gap: 2px; padding: 3px; border-radius: 13px; background: {{hair}}">'
            '<button type="button" onClick="{{setNone}}" style="{{sNone}}">None</button>'
            '<button type="button" onClick="{{setDots}}" style="{{sDots}}">Dots</button>'
            '<button type="button" onClick="{{setLines}}" style="{{sLines}}">Lines</button></div>'
            '<div style="display: flex; flex-direction: column; gap: 6px; font-size: 13px"><span style="font-weight: 500">Spacing</span>'
            '<div style="display: flex; gap: 2px; padding: 3px; border-radius: 13px; background: {{hair}}">'
            '<button type="button" onClick="{{sp05}}" style="{{s05}}">0.5 m</button>'
            '<button type="button" onClick="{{sp1}}" style="{{s1}}">1 m</button>'
            '<button type="button" onClick="{{sp2}}" style="{{s2}}">2 m</button>'
            '<button type="button" onClick="{{sp5}}" style="{{s5}}">5 m</button></div>'
            '<label style="display: flex; align-items: center; justify-content: space-between; gap: 10px; color: {{sub}}">Or type a spacing'
            '<span style="display: flex; align-items: center; gap: 6px"><input type="number" min="0.1" max="10" step="0.1" value="{{gspNum}}" onChange="{{setSp}}" onInput="{{setSp}}" aria-label="Grid spacing in metres" style="width: 64px; height: 32px; box-sizing: border-box; border-radius: 9px; border: 1px solid {{hair}}; background: {{bg}}; color: {{ink}}; font: inherit; font-size: 13px; font-weight: 600; text-align: center"><span style="color: {{ink}}">m</span></span></label></div>'
            '<label style="display: flex; flex-direction: column; gap: 6px; font-size: 13px"><span style="display: flex; justify-content: space-between"><span style="font-weight: 500">Opacity</span><span style="color: {{sub}}; font-variant-numeric: tabular-nums">{{gop}}</span></span>'
            '<input type="range" min="10" max="100" step="5" value="{{gopNum}}" onInput="{{setOp}}" onChange="{{setOp}}" style="width: 100%; accent-color: {{acc}}"></label>'
            '<div style="font-size: 12px; color: {{sub}}">Strokes snap to the grid when snapping is on</div>'
            '</div></sc-if>')

AICON = {'snap': '<path d="M5 3.5v8.5a7 7 0 0 0 14 0V3.5h-4.4V12a2.6 2.6 0 0 1-5.2 0V3.5z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="M5 7.8h4.4M14.6 7.8H19" fill="none" stroke="currentColor" stroke-width="1.6"/>', 'layers': '<rect x="8.5" y="2.5" width="12" height="14" rx="1.5" fill="{{gCap}}"/><rect x="6" y="4.8" width="12" height="14.5" rx="1.5" fill="{{gBody}}"/><rect x="3.5" y="7" width="12.5" height="14.5" rx="1.5" fill="{{gWhite}}" stroke="{{gCap}}" stroke-width="0.8"/><path d="M6 17l3-3.2 2.6 2 2.5-3.4" fill="none" stroke="{{gTip}}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>', 'floors': '<rect x="6" y="2.5" width="12" height="19" rx="1.4" fill="{{gBody}}"/><rect x="6" y="2.5" width="3" height="19" rx="1.2" fill="{{gCap}}"/><path d="M6 7h12M6 11h12M6 15h12" stroke="{{gTip}}" stroke-width="1.2"/><rect x="11" y="17.5" width="3" height="4" fill="{{gTip}}"/>', 'dims': '<rect x="5" y="3" width="14" height="10" rx="1.2" fill="{{gBody}}"/><path d="M5 14.5v6M19 14.5v6" stroke="{{gCap}}" stroke-width="1.3" stroke-linecap="round"/><path d="M5 18h14" stroke="{{gTip}}" stroke-width="1.4"/><path d="M3.6 19.4l2.8-2.8M17.6 19.4l2.8-2.8" stroke="{{gTip}}" stroke-width="1.8" stroke-linecap="round"/>', 'areas': '<rect x="3" y="3" width="18" height="18" rx="2" fill="{{gLight}}"/><path d="M5.5 5.5h8v6h5v7h-13z" fill="{{gBody}}"/><path d="M5.5 5.5h8v6h5v7h-13z" fill="none" stroke="{{gTip}}" stroke-width="1.3" stroke-linejoin="round"/><path d="M8.5 15.5h4" stroke="{{gTip}}" stroke-width="1.3" stroke-linecap="round"/>', 'diagram': '<path d="M4 19.5C6 12 11 8.5 17 8.5" fill="none" stroke="{{gBody}}" stroke-width="3.6" stroke-linecap="round"/><path d="M4 19.5C6 12 11 8.5 17 8.5" fill="none" stroke="{{gMetal}}" stroke-width="1" stroke-dasharray="1.6 2" stroke-linecap="round"/><path d="M15.5 3.8L21.5 8.6 15.5 13.3Z" fill="{{gTip}}"/>', 'views': '<rect x="2.5" y="7" width="19" height="13" rx="2.6" fill="{{gBody}}"/><rect x="6" y="4.5" width="6" height="3.5" rx="1" fill="{{gCap}}"/><circle cx="12" cy="13.5" r="4.6" fill="{{gTip}}"/><circle cx="12" cy="13.5" r="2" fill="{{gMetal}}"/><rect x="16.5" y="9" width="2.6" height="1.6" rx="0.6" fill="{{gWhite}}"/>', 'sun': '<path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1" stroke="{{gCap}}" stroke-width="2" stroke-linecap="round"/><circle cx="12" cy="12" r="4.6" fill="{{gTip}}"/>', 'section': '<rect x="5" y="3" width="14" height="18" rx="1.4" fill="{{gBody}}"/><path d="M3 15.5L21 9.5V13L3 19z" fill="#F2CFC7"/><path d="M3 15.5L21 9.5" stroke="{{gTip}}" stroke-width="1.3" stroke-linecap="round"/><rect x="5" y="3" width="4" height="18" rx="1.2" fill="{{gCap}}" fill-opacity="0.6"/>', 'site': '<path d="M4.4 2H15.6L21 7.4V20.6A1.4 1.4 0 0 1 19.6 22H4.4A1.4 1.4 0 0 1 3 20.6V3.4A1.4 1.4 0 0 1 4.4 2z" fill="{{gBody}}"/><path d="M15.6 2V6a1.4 1.4 0 0 0 1.4 1.4H21z" fill="{{gCap}}"/><path d="M6 10.2L17.6 11.6 18 19 6.8 18z" fill="none" stroke="{{gTip}}" stroke-width="1.3" stroke-linejoin="round"/><path d="M9 12.9l4.6.5-.3 3.1-4-.4z" fill="{{gTip}}"/>', 'grid': '<rect x="3" y="3" width="18" height="18" rx="2.2" fill="{{gLight}}"/><path d="M9 3v18M15 3v18M3 9h18M3 15h18" stroke="{{gCap}}" stroke-width="1"/><circle cx="15" cy="9" r="2" fill="{{gTip}}"/>', 'export': '<path d="M3.5 12.5v6.5a2 2 0 002 2h13a2 2 0 002-2v-6.5h-4v4h-9v-4z" fill="{{gBody}}"/><path d="M12 15V4.5" stroke="{{gTip}}" stroke-width="1.8" stroke-linecap="round"/><path d="M7.8 8.2L12 3.6l4.2 4.6" fill="none" stroke="{{gTip}}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'}
