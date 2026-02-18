import webview
import uuid

class Element:
    def __init__(self, id=None, **styles):
        self.id = id if id else str(uuid.uuid4())[:8]
        self.styles = styles
    def apply_styles(self):
        return "; ".join([f"{k.replace('_', '-')}: {v}" for k, v in self.styles.items()])

class Box(Element):
    def __init__(self, children=None, orientation="vertical", id=None, **styles):
        super().__init__(id=id, **styles)
        self.children = children or []
        self.styles.update({
            "display": "flex",
            "flex-direction": "column" if orientation == "vertical" else "row",
            "gap": styles.get("gap", "10px"),
            "padding": styles.get("padding", "10px"),
            "min-height": "50px",
            "border": "1px dashed #444"
        })
    def render(self):
        child_html = "".join([c.render() for c in self.children])
        return f'<div id="{self.id}" onclick="window.selectElement(event, \'{self.id}\')" class="comp" style="{self.apply_styles()}">{child_html}</div>'

class Text(Element):
    def __init__(self, content, id=None, **styles):
        super().__init__(id=id, **styles)
        self.content = content
    def render(self):
        return f'<p id="{self.id}" onclick="window.selectElement(event, \'{self.id}\')" class="comp" style="{self.apply_styles()}">{self.content}</p>'

class Button(Element):
    def __init__(self, content, on_click=None, id=None, **styles):
        styles.setdefault("background", "#00ffcc")
        styles.setdefault("color", "black")
        styles.setdefault("border", "none")
        styles.setdefault("padding", "10px")
        styles.setdefault("border-radius", "5px")
        super().__init__(id=id, **styles)
        self.content = content
        self.on_click = on_click
    def render(self):
        click_attr = f'onclick="window.selectElement(event, \'{self.id}\'); pywebview.api.{self.on_click}()"' if self.on_click else f'onclick="window.selectElement(event, \'{self.id}\')"'
        return f'<button id="{self.id}" {click_attr} class="comp" style="{self.apply_styles()}">{self.content}</button>'
    
class App:
    def __init__(self, title="GenuineOS Studio Pro"):
        self.title = title
        self.root = None
        self.functions = {}

    def build(self, root_element):
        self.root = root_element

    def expose(self, func):
        self.functions[func.__name__] = func
        return func

    def run(self):
        main_content = self.root.render() if self.root else ""
        
        full_html = f"""
        <html>
        <head>
            <style>
                body {{ display: flex; margin: 0; background: #0a0a0a; color: white; font-family: 'Segoe UI', sans-serif; height: 100vh; overflow: hidden; }}
                
                /* Side menus */
                #toolbox, #props {{ 
                    width: 280px; background: #161616; padding: 15px; border: 1px solid #333; 
                    overflow-y: auto; z-index: 10; display: block; 
                }}
                
                /* Workspace container */
                #canvas-container {{ 
                    flex-grow: 1; display: flex; flex-direction: column; background: #000; 
                    overflow: hidden; position: relative; align-items: center; justify-content: flex-start;
                }}
                
                #canvas {{ 
                    width: 100%; height: 100%; padding: 40px; background: #000; 
                    background-image: radial-gradient(#222 1px, transparent 1px); 
                    background-size: 20px 20px; overflow: auto; position: relative; 
                    border: 1px solid #222; transition: all 0.5s cubic-bezier(0.175, 0.885, 0.32, 1.275);
                }}
                
                .mobile-mode {{ 
                    width: 375px !important; height: 667px !important; 
                    margin: 40px auto !important; border: 12px solid #333 !important; 
                    border-radius: 40px; flex-grow: 0 !important; flex-shrink: 0 !important;
                    box-shadow: 0 0 50px rgba(0,255,204,0.2);
                }}

                .tool {{ padding: 12px; background: #2a2a2a; margin-bottom: 10px; border-radius: 8px; cursor: grab; border: 1px solid #444; text-align: center; transition: 0.2s; }}
                .tool:hover {{ border-color: #00ffcc; background: #333; }}
                .comp {{ cursor: move; transition: outline 0.1s; position: absolute !important; min-width: 30px; min-height: 30px; box-sizing: border-box; }}
                .selected {{ outline: 2px solid #00ffcc !important; box-shadow: 0 0 15px #00ffcc; z-index: 1000 !important; }}
                
                .toggle-btn {{ background: #222; color: #00ffcc; border: 1px solid #444; padding: 6px 12px; cursor: pointer; border-radius: 4px; font-size: 12px; transition: 0.3s; margin-bottom: 5px; }}
                .toggle-btn:hover {{ background: #00ffcc; color: black; }}
                
                /* تحسين تموضع أزرار الطوارئ */
                #show-toolbox {{ position: absolute; left: 15px; top: 15px; z-index: 100; display: none; box-shadow: 0 0 10px #000; }}
                #show-props {{ position: absolute; right: 15px; top: 15px; z-index: 100; display: none; box-shadow: 0 0 10px #000; }}

                @keyframes bounce {{ 0%, 20%, 50%, 80%, 100% {{transform: translateY(0);}} 40% {{transform: translateY(-20px);}} 60% {{transform: translateY(-10px);}} }}
                .ani-bounce {{ animation: bounce 2s infinite; }}
                
                .prop-group {{ background: #1f1f1f; padding: 12px; border-radius: 8px; margin-bottom: 15px; border: 1px solid #333; }}
                label {{ display: block; width: 100%; margin-bottom: 8px; font-size: 12px; color: #aaa; }}
                input, select {{ background: #111; border: 1px solid #444; color: white; padding: 8px; border-radius: 4px; width: 100%; box-sizing: border-box; margin-bottom: 10px; }}
                .del-btn {{ background: #ff4444; color: white; border: none; padding: 12px; width: 100%; border-radius: 6px; cursor: pointer; font-weight: bold; }}
            </style>
        </head>
        <body>
            <button id="show-toolbox" class="toggle-btn" onclick="toggle('toolbox')">☰ الأدوات</button>

            <div id="toolbox">
                <button class="toggle-btn" onclick="toggle('toolbox')">⇇ طي الأدوات</button>
                <h3 style="color: #00ffcc; margin-top: 15px;">المكعبات</h3>
                <div class="tool" draggable="true" ondragstart="event.dataTransfer.setData('type', 'box')">⬛ صندوق</div>
                <div class="tool" draggable="true" ondragstart="event.dataTransfer.setData('type', 'text')">T نص</div>
                <div class="tool" draggable="true" ondragstart="event.dataTransfer.setData('type', 'button')">🔘 زر</div>
                <div class="tool" draggable="true" ondragstart="event.dataTransfer.setData('type', 'image')">🖼 صورة</div>
                <hr style="border: 0.5px solid #333;">
                <button class="toggle-btn" style="width:100%" onclick="toggleMobile()">📱 وضع الهاتف (On/Off)</button>
            </div>
            
            <div id="canvas-container">
                <div id="canvas" ondragover="event.preventDefault()" ondrop="handleDrop(event)">
                    <h2 id="placeholder" style="color: #222; text-align: center; margin-top: 20%; pointer-events: none;">اسحب وابدأ البناء يا غالب</h2>
                    {main_content}
                </div>
            </div>

            <button id="show-props" class="toggle-btn" onclick="toggle('props')">الخصائص ☰</button>

            <div id="props">
                <button class="toggle-btn" onclick="toggle('props')">إخفاء الخصائص ⇉</button>
                <div id="editor" style="display:none;">
                    <div class="prop-group">
                        <label>الأنيميشن (Animation)</label>
                        <select id="prop-ani" onchange="updateEl()">
                            <option value="">بدون حركة</option>
                            <option value="ani-bounce">قفز (Bounce)</option>
                        </select>
                    </div>
                    <div class="prop-group">
                        <label>النص (Text)</label>
                        <input id="prop-text" type="text" oninput="updateEl()">
                        <label>الألوان</label>
                        <input id="prop-bg" type="color" oninput="updateEl()">
                    </div>
                    <div class="prop-group">
                        <label>الأبعاد (W x H)</label>
                        <div style="display:flex; gap:5px;">
                            <input id="prop-w" type="number" oninput="updateEl()">
                            <input id="prop-h" type="number" oninput="updateEl()">
                        </div>
                    </div>
                    <button class="del-btn" onclick="deleteEl()">حذف 🗑</button>
                </div>
            </div>

            <script>
                let selectedId = null;
                const SNAP_SIZE = 20;

                function toggleMobile() {{
                    const canvas = document.getElementById('canvas');
                    canvas.classList.toggle('mobile-mode');
                    canvas.parentElement.scrollTo(0,0);
                }}

                // --- Modification required here ---
                function toggle(id) {{
                    const el = document.getElementById(id);
                    const showBtn = id === 'toolbox' ? document.getElementById('show-toolbox') : document.getElementById('show-props');
                    
                    // استخدام الحساب الفعلي للمتصفح لتجنب تعارض الـ CSS
                    const isHidden = window.getComputedStyle(el).display === "none";

                    if (isHidden) {{
                        el.style.display = "block";
                        showBtn.style.display = "none";
                    }} else {{
                        el.style.display = "none";
                        showBtn.style.display = "block";
                    }}
                }}

                window.selectElement = function(ev, id) {{
                    if(ev) ev.stopPropagation();
                    if(selectedId) document.getElementById(selectedId)?.classList.remove('selected');
                    selectedId = id;
                    const el = document.getElementById(id);
                    if(!el) return;
                    el.classList.add('selected');
                    document.getElementById('editor').style.display = 'block';
                    
                    document.getElementById('prop-text').value = el.innerText || "";
                    document.getElementById('prop-w').value = parseInt(el.style.width) || el.offsetWidth;
                    document.getElementById('prop-h').value = parseInt(el.style.height) || el.offsetHeight;
                    
                    const currentAni = Array.from(el.classList).find(c => c.startsWith('ani-')) || "";
                    document.getElementById('prop-ani').value = currentAni;
                }};

                function updateEl() {{
                    const el = document.getElementById(selectedId);
                    if(!el) return;
                    const ani = document.getElementById('prop-ani').value;
                    
                    el.classList.forEach(c => {{ if(c.startsWith('ani-')) el.classList.remove(c); }});
                    if(ani) el.classList.add(ani);

                    if(el.tagName !== 'BUTTON') el.innerText = document.getElementById('prop-text').value;
                    else el.textContent = document.getElementById('prop-text').value;

                    el.style.backgroundColor = document.getElementById('prop-bg').value;
                    el.style.width = document.getElementById('prop-w').value + 'px';
                    el.style.height = document.getElementById('prop-h').value + 'px';
                }}

                function handleDrop(ev) {{
                    ev.preventDefault();
                    document.getElementById('placeholder').style.display = 'none';
                    const type = ev.dataTransfer.getData('type');
                    const id = 'gen-' + Math.random().toString(36).substr(2, 5);
                    const newEl = document.createElement(type === 'button' ? 'button' : 'div');
                    newEl.id = id;
                    newEl.className = 'comp';
                    
                    const rect = ev.currentTarget.getBoundingClientRect();
                    const x = ev.clientX - rect.left;
                    const y = ev.clientY - rect.top;

                    newEl.style.left = Math.round(x / SNAP_SIZE) * SNAP_SIZE + 'px';
                    newEl.style.top = Math.round(y / SNAP_SIZE) * SNAP_SIZE + 'px';
                    newEl.style.width = '100px';
                    newEl.style.height = '100px';
                    newEl.style.backgroundColor = '#333';
                    newEl.innerText = type;
                    newEl.onclick = (e) => window.selectElement(e, id);
                    makeDraggable(newEl);
                    document.getElementById('canvas').appendChild(newEl);
                    window.selectElement(null, id);
                }}

                function makeDraggable(el) {{
                    let p1=0, p2=0, p3=0, p4=0;
                    el.onmousedown = (e) => {{
                        if (e.target !== el) return;
                        p3 = e.clientX; p4 = e.clientY;
                        document.onmouseup = () => {{
                            document.onmouseup = null; document.onmousemove = null;
                            el.style.left = Math.round(el.offsetLeft / SNAP_SIZE) * SNAP_SIZE + "px";
                            el.style.top = Math.round(el.offsetTop / SNAP_SIZE) * SNAP_SIZE + "px";
                        }};
                        document.onmousemove = (e) => {{
                            p1 = p3 - e.clientX; p2 = p4 - e.clientY;
                            p3 = e.clientX; p4 = e.clientY;
                            el.style.top = (el.offsetTop - p2) + "px";
                            el.style.left = (el.offsetLeft - p1) + "px";
                        }};
                    }}
                }}

                function deleteEl() {{
                    if(selectedId) {{
                        document.getElementById(selectedId).remove();
                        document.getElementById('editor').style.display = 'none';
                        selectedId = null;
                    }}
                }}
            </script>
        </body>
        </html>
        """
        return full_html
           
        @self.expose
        def on_drop_success(element_type):
            print(f" Added {{element_type}}")

        window = webview.create_window(self.title, html=full_html, js_api=type('API', (), self.functions))
        webview.start()

if __name__ == "__main__":
    try:
        my_app = App()
        # Add a default element so the screen doesn't appear blank
        my_app.build(Box(width="100%", height="100%")) 
        app = App() # Now Python knows what App is
        content = my_app.run()
        
        # Run window
        import webview
        webview.create_window("GenuineOS Project - Master غالب", html=content)
        webview.start()
    except Exception as e:
        print(f" An error occurred while saving {e}")