from ui import PANEL, icon

BODY = '<rect x="3" y="11" width="31" height="10" rx="3" fill="{{gBody}}"/><rect x="3" y="11" width="6" height="10" rx="2.2" fill="{{gCap}}"/>'
GLYPH = {
 "fineliner": BODY + '<rect x="33" y="12" width="7" height="8" rx="1.2" fill="{{gMetal}}"/><path d="M40 12.6L47 14.8V17.2L40 19.4Z" fill="{{gMetal}}"/><rect x="47" y="15.3" width="11" height="1.4" rx="0.7" fill="{{gTip}}"/>',
 "pencil": BODY + '<path d="M9 14.3H34M9 17.7H34" stroke="{{gCap}}" stroke-width="0.6"/><path d="M34 11L52 15.1V16.9L34 21Z" fill="#DCC29A"/><path d="M47.6 14.1L58.5 16 47.6 17.9Z" fill="{{gTip}}"/>',
 "marker": '<rect x="3" y="10" width="31" height="12" rx="3.5" fill="{{gBody}}"/><rect x="3" y="10" width="6" height="12" rx="2.5" fill="{{gCap}}"/><rect x="33" y="10.5" width="6" height="11" rx="1.5" fill="{{gMetal}}"/><path d="M39 12H49L57.5 17.2 49 20.6H39Z" fill="{{gTip}}"/>',
 "tone": '<rect x="3" y="12.5" width="29" height="7" rx="3.5" fill="{{gBody}}"/><path d="M31 12L41 13.2V18.8L31 20Z" fill="{{gMetal}}"/><path d="M41 13.2C50 12.6 59 14.6 61 16 59 17.4 50 19.4 41 18.8Z" fill="{{gTip}}"/>',
 "eraser": '<g transform="rotate(-40 32 14)"><path d="M29 8H42.5a2.5 2.5 0 012.5 2.5V18.5a2.5 2.5 0 01-2.5 2.5H29Z" fill="{{gBody}}" stroke="{{gTip}}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M29 8H22a3 3 0 00-3 3V18a3 3 0 003 3H29Z" fill="#ECE8E1" stroke="{{gTip}}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></g><path d="M29.5 26.6H46" fill="none" stroke="{{gTip}}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>',
 "cutter": '<path d="M38.6 22.8C36.6 24.6 34 25.4 31 25.2 24.4 24.8 20 20.4 20.4 14.6 20.8 8.6 25.8 4.4 32.2 4.6 38.6 4.8 43 8.8 43 14.2" fill="{{gBody}}" fill-opacity="0.35" stroke="{{gTip}}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="3.4 3.3"/><path d="M34.6 14.4L46 19.2 41.2 21.2 39 26Z" fill="{{gTip}}" stroke="{{gTip}}" stroke-width="1.4" stroke-linejoin="round"/>',
 "text": '<text x="32" y="21.5" text-anchor="middle" font-family="Inter, -apple-system, sans-serif" font-size="15" font-weight="600" fill="{{gTip}}">Aa</text><path d="M20 25H44" stroke="{{gCap}}" stroke-width="1.2" stroke-linecap="round"/>',
 "dimension": '<path d="M10 16H54M10 11V21M54 11V21" stroke="{{gTip}}" stroke-width="1.4"/><path d="M15 13L10 16 15 19M49 13L54 16 49 19" fill="none" stroke="{{gTip}}" stroke-width="1.4" stroke-linejoin="round"/>',
 "arrow": '<path d="M8 22C20 22 30 12 50 12" fill="none" stroke="{{gTip}}" stroke-width="1.6" stroke-linecap="round" stroke-dasharray="4 3"/><path d="M45 7.5L52 12 45 16.5" fill="none" stroke="{{gTip}}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>',
 "library": '<path d="M22 3.5c4 0 6.2 2.4 6.6 5 2.6.9 4 3 3.7 5.6-.3 3.2-3 5.2-6.2 5.2h-8.2c-3.2 0-5.9-2-6.2-5.2-.3-2.6 1.1-4.7 3.7-5.6.4-2.6 2.6-5 6.6-5Z" fill="{{gBody}}" stroke="{{gTip}}" stroke-width="1.3" stroke-linejoin="round"/><path d="M22 13v15.5M22 20l4-3.6M22 17.5l-3.4-3" stroke="{{gTip}}" stroke-width="1.6" stroke-linecap="round" fill="none"/><circle cx="43" cy="9.4" r="2.9" fill="{{gTip}}"/><path d="M39.2 14h7.6c1 0 1.7.8 1.7 1.7v5.6h-2v7.2h-7v-7.2h-2v-5.6c0-.9.7-1.7 1.7-1.7Z" fill="{{gTip}}"/>',
 "guides": '<path d="M13 26.5H44V5.5Z" fill="{{gBody}}" fill-opacity="0.45" stroke="{{gTip}}" stroke-width="1.5" stroke-linejoin="round"/><path d="M22.5 23.2H40.6V10.9Z" fill="{{bg}}" stroke="{{gTip}}" stroke-width="1.1" stroke-linejoin="round"/><path d="M17 26.5v-2.2M21 26.5v-1.4M25 26.5v-2.2M29 26.5v-1.4M33 26.5v-2.2M37 26.5v-1.4" stroke="{{gTip}}" stroke-width="1"/><path d="M44 21.5h-2.6v5" fill="none" stroke="{{gTip}}" stroke-width="1"/>',
}
NAMES = [("fineliner", "Fineliner", "Crisp ink"), ("pencil", "Pencil", "Soft graphite"), ("marker", "Marker", "Felt tip"),
         ("tone", "Watercolour", "Soft wash"), ("eraser", "Eraser", "Stroke or part"), ("cutter", "Lasso", "Draw round lines"),
         ("text", "Text", "Notes and labels"), ("dimension", "Dimension", "Measured lines"), ("arrow", "Arrow", "Diagram arrows")]

def glyph(name, w=64, h=32, label=None):
    a = f'role="img" aria-label="{label}"' if label else 'aria-hidden="true"'
    return f'<svg width="{w}" height="{h}" viewBox="0 0 64 32" {a}>{GLYPH[name]}</svg>'

def rail(tool="fineliner", size="0.35", opacity="100%", top=112, left=24, active=None, colour="{{ink}}", op_val=0.75):
    """Left tool rail, in the spirit of Feather's: current tool, colour, size, opacity, guides."""
    out = f'''<div style="position: absolute; left: {left}px; top: {top}px; width: 68px; border-radius: 24px; padding: 8px 0 10px; display: flex; flex-direction: column; align-items: center; gap: 6px; {PANEL}">
<button type="button" aria-label="Tools: {tool}" style="width: 56px; height: 52px; border: 0; border-radius: 16px; padding: 0; display: flex; align-items: center; justify-content: center; background: {{{{accSoft}}}}; cursor: pointer">{glyph(tool, 52, 26)}</button>
<div style="width: 36px; height: 1px; background: {{{{hair}}}}; margin: 4px 0"></div>
<button type="button" aria-label="Colour" style="width: 44px; height: 44px; border: 0; border-radius: 22px; padding: 0; display: flex; align-items: center; justify-content: center; background: transparent; cursor: pointer"><span style="width: 28px; height: 28px; border-radius: 14px; background: {colour}; box-shadow: 0 0 0 2px {{{{panel}}}}, 0 0 0 3.5px {{{{hair}}}}"></span></button>
<button type="button" aria-label="Line size {size} mm" style="width: 56px; border: 0; padding: 4px 0; display: flex; flex-direction: column; align-items: center; gap: 4px; background: transparent; cursor: pointer; color: {{{{sub}}}}">
<span style="width: 32px; height: 32px; border-radius: 16px; border: 1.5px solid {{{{hair}}}}; display: flex; align-items: center; justify-content: center"><span style="width: 5px; height: 5px; border-radius: 3px; background: {{{{ink}}}}"></span></span>
<span style="font-size: 11px; font-weight: 500; font-variant-numeric: tabular-nums">{size}</span></button>
<button type="button" aria-label="Opacity {opacity}" style="width: 56px; border: 0; padding: 4px 0; display: flex; flex-direction: column; align-items: center; gap: 4px; background: transparent; cursor: pointer; color: {{{{sub}}}}">
<span style="width: 32px; height: 32px; border-radius: 16px; background: {{{{sub}}}}; opacity: {op_val}"></span>
<span style="font-size: 11px; font-weight: 500; font-variant-numeric: tabular-nums">{opacity}</span></button>
<div style="width: 36px; height: 1px; background: {{{{hair}}}}; margin: 4px 0"></div>
<button type="button" aria-label="Ruler and protractor" style="width: 56px; height: 44px; border: 0; border-radius: 14px; padding: 0; display: flex; align-items: center; justify-content: center; background: transparent; cursor: pointer">{glyph("guides", 46, 23)}</button>
</div>'''
    if active:
        lab = {"colour": 'aria-label="Colour"', "size": 'aria-label="Line size', "opacity": 'aria-label="Opacity', "guides": 'aria-label="Ruler and protractor"'}.get(active)
        if lab:
            k = out.index(lab)
            e = out.index("background: transparent;", k)
            out = out[:e] + "background: {{accSoft}}; border-radius: 16px;" + out[e + len("background: transparent;"):]
    return out

def collapsible(state, right_or_left, x, top, width, title, extra_head, content, closed_label):
    """A panel whose header folds it into a small pill. state = 'views' etc."""
    open_v, closed_v, tog = state + "Open", state + "Closed", "toggle" + state.capitalize()
    chev_up = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 15l6-6 6 6"/></svg>'
    chev_dn = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>'
    return f'''<sc-if value="{{{{{open_v}}}}}" hint-placeholder-val="{{{{ true }}}}">
<div style="position: absolute; {right_or_left}: {x}px; top: {top}px; width: {width}px; box-sizing: border-box; border-radius: 20px; padding: 10px 14px 14px; display: flex; flex-direction: column; gap: 10px; {PANEL}">
<button type="button" onClick="{{{{{tog}}}}}" aria-label="Collapse {title}" style="border: 0; background: transparent; padding: 2px 0; display: flex; justify-content: space-between; align-items: center; cursor: pointer; color: {{{{ink}}}}">
<span style="font-size: 13px; font-weight: 600">{title}</span><span style="display: flex; align-items: center; gap: 8px; color: {{{{sub}}}}; font-size: 12px">{extra_head}{chev_up}</span></button>
{content}
</div>
</sc-if>
<sc-if value="{{{{{closed_v}}}}}" hint-placeholder-val="{{{{ false }}}}">
<button type="button" onClick="{{{{{tog}}}}}" aria-label="Show {title}" style="position: absolute; {right_or_left}: {x}px; top: {top}px; height: 44px; box-sizing: border-box; border: 0; border-radius: 16px; padding: 0 14px; display: flex; align-items: center; gap: 10px; cursor: pointer; color: {{{{ink}}}}; {PANEL}">
<span style="font-size: 13px; font-weight: 600">{title}</span><span style="font-size: 12px; color: {{{{sub}}}}">{closed_label}</span>{chev_dn}</button>
</sc-if>'''
