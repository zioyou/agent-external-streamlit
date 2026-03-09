import streamlit as st
import requests
import json
import os
import threading
import time
from datetime import datetime

st.set_page_config(layout="wide", page_title="Zio Agent Protocol Tester", page_icon="🚀")

# State Management
if 'thread_id' not in st.session_state:
    st.session_state.thread_id = ""
if 'agent_id' not in st.session_state:
    st.session_state.agent_id = ""
if 'run_history' not in st.session_state:
    st.session_state.run_history = []

st.sidebar.title("🚀 Zio Agent Tester")
st.sidebar.caption("Agent Protocol Standard API UI")

base_url = st.sidebar.text_input("Zio Endpoint URL", value="http://localhost:8000")

# --- UI 개선: 가장 중요한 컨텍스트 입력을 위로 ---
st.sidebar.subheader("📌 현재 연결된 컨텍스트")
st.session_state.agent_id = st.sidebar.text_input("🔑 Agent ID", value=st.session_state.agent_id)
st.session_state.thread_id = st.sidebar.text_input("🧵 Thread ID", value=st.session_state.thread_id)

st.sidebar.markdown("---")
# --- [New] 에이전트 도구 목록 시각화 ---
if st.session_state.agent_id:
    with st.sidebar.expander("🛠️ Available Tools", expanded=True):
        try:
            res = requests.get(f"{base_url}/agents/{st.session_state.agent_id}/schemas")
            if res.status_code == 200:
                schema_data = res.json()
                tools = schema_data.get("tools")
                if tools:
                    for t in tools:
                        # 한글 타이틀과 기술적인 ID를 함께 표시
                        st.markdown(f"**{t.get('title')}** (`{t.get('name')}`)")
                        st.caption(t.get("description") or "No description provided.")
                        # 파라미터가 있다면 작게 표시
                        params = t.get("parameters", [])
                        if params:
                            # p.get("name")이 None인 경우를 대비해 필터링
                            param_names = [str(p.get("name")) for p in params if p and p.get("name")]
                            if param_names:
                                st.write(f"  - Params: `{', '.join(param_names)}` ")
                        st.divider()
                else:
                    st.info("이 에이전트는 연결된 도구가 없습니다.")
            else:
                st.error("도구 정보를 가져올 수 없습니다.")
        except Exception as e:
            st.error(f"Error: {str(e)}")

st.sidebar.markdown("---")

menu = [
    "🏠 Overview",
    "🤖 1. Agents (검색 및 조회)",
    "🧵 2. Threads (대화 세션)",
    "⚡ 3. Runs (에이전트 실행 및 관제)",
    "💾 4. Store (상태 및 지식 보관)"
]
choice = st.sidebar.radio("엔드포인트 카테고리", menu)

# --- SSE Background Listener ---
class SSELog:
    def __init__(self):
        self.logs = []
        self.lock = threading.Lock()

    def add(self, msg):
        with self.lock:
            ts = datetime.now().strftime("%H:%M:%S")
            self.logs.append(f"[{ts}] {msg}")
            if len(self.logs) > 40:
                self.logs.pop(0)

    def clear(self):
        with self.lock:
            self.logs = []

@st.cache_resource
def get_sse_log():
    return SSELog()

sse_log = get_sse_log()

def sse_worker(url, log_obj):
    while True:
        try:
            with requests.get(url, stream=True, timeout=10) as r:
                for line in r.iter_lines():
                    if line:
                        decoded = line.decode('utf-8')
                        if decoded.startswith('data: '):
                            try:
                                data_str = decoded[6:]
                                data = json.loads(data_str)
                                msg = ""
                                if isinstance(data, dict):
                                    msg = data.get("message") or data.get("content") or data.get("status") or str(data)
                                else:
                                    msg = str(data)
                                if msg: log_obj.add(msg)
                            except: pass
        except:
            time.sleep(3)

if 'sse_thread_started' not in st.session_state:
    sse_api_url = f"{base_url}/api/sse/ai-status"
    t = threading.Thread(target=sse_worker, args=(sse_api_url, sse_log), daemon=True)
    t.start()
    st.session_state.sse_thread_started = True

# --- SSE 로그를 하단 Expander로 이동하여 공간 절약 ---
with st.sidebar.expander("📡 Live Activity (Full Stream)", expanded=True):
    if st.button("Clear Logs", key="clear_sse"):
        sse_log.clear()
    sse_container = st.empty()
    with sse_container.container(height=300):
        current_logs = list(sse_log.logs)
        for entry in reversed(current_logs):
            st.caption(entry)

def safe_json(resp):
    try:
        return resp.json(), resp.status_code
    except:
        return resp.text, resp.status_code

if choice == "🏠 Overview":
    st.title("Zio Agent Protocol Tester")
    st.markdown("""
    이 앱은 Zio의 **Agent Protocol API**를 외부에서 원격으로 제어하고 시각적으로 테스트하기 위해 구축된 전용 UI입니다.
    
    ### 🎯 사용 순서 가이드
    1. 좌측 메뉴 **🤖 1. Agents**에서 동작중인 에이전트를 검색하여 자동 셋업 (`Search Agents`)
    2. 좌측 메뉴 **🧵 2. Threads**에서 새로운 대화 방(Thread)을 생성하여 메모리 공간 확보 (`Create Thread`)
    3. 좌측 메뉴 **⚡ 3. Runs**에서 실제 메시지(`한진호가 보내온 메일...`)를 전송하고 LangGraph 에이전트의 답변을 실시간으로 확인
    """)

elif choice == "🤖 1. Agents (검색 및 조회)":
    st.title("🤖 Agents API")
    tab1, tab2, tab3 = st.tabs(["[POST] /agents/search", "[GET] /agents/{id}", "[GET] /agents/{id}/schemas"])
    
    with tab1:
        st.subheader("에이전트 목록 검색")
        if st.button("Search Agents"):
            with st.spinner("서버에서 에이전트를 찾는 중..."):
                res = requests.post(f"{base_url}/agents/search", json={"limit": 10})
                data, status = safe_json(res)
                if status == 200 and data:
                    st.success(f"**{len(data)}개**의 에이전트 발견!")
                    
                    # 자동 셋업 버튼
                    agent = data[0]
                    if st.button(f"'{agent.get('name')}' 에이전트를 테스트 대상으로 설정"):
                        st.session_state.agent_id = str(agent.get('agent_id'))
                        st.rerun()
                        
                    st.json(data)
                else:
                    st.warning("발견된 에이전트가 없거나 오류가 발생했습니다.")
                    st.json(data)
                
    with tab2:
        st.subheader("단일 에이전트 정보 조회")
        if st.button("Get Agent"):
            if not st.session_state.agent_id: st.error("좌측에서 Agent ID를 설정해주세요.")
            else:
                res = requests.get(f"{base_url}/agents/{st.session_state.agent_id}")
                data, status = safe_json(res)
                st.write(f"**HTTP {status}**")
                st.json(data)

    with tab3:
        st.subheader("에이전트 입출력 스키마 조회")
        if st.button("Get Agent Schemas"):
            if not st.session_state.agent_id: st.error("좌측에서 Agent ID를 설정해주세요.")
            else:
                res = requests.get(f"{base_url}/agents/{st.session_state.agent_id}/schemas")
                data, status = safe_json(res)
                st.write(f"**HTTP {status}**")
                st.json(data)

elif choice == "🧵 2. Threads (대화 세션)":
    st.title("🧵 Threads API")
    st.write("멀티턴 대화의 기억을 보존하는 컨텍스트 방입니다.")
    
    tab1, tab2 = st.tabs(["[POST] /threads (생성)", "[GET] /threads/{id} (역사 조회)"])
    
    with tab1:
        st.subheader("새로운 스레드(기억공간) 발급")
        if st.button("Create Thread"):
            res = requests.post(f"{base_url}/threads", json={})
            data, status = safe_json(res)
            st.json(data)
            if status == 200:
                st.session_state.thread_id = data.get("thread_id")
                st.success("✅ 새로운 Thread ID가 좌측 메뉴의 컨텍스트에 설정되었습니다.")
                
    with tab2:
        st.subheader("스레드 내부 기억공간 확인")
        if st.button("Get Thread History"):
            if not st.session_state.thread_id: st.error("Thread ID가 없습니다.")
            else:
                res = requests.get(f"{base_url}/threads/{st.session_state.thread_id}")
                data, status = safe_json(res)
                st.write(f"**HTTP {status}**")
                
                if status == 200:
                    messages = data.get("messages", [])
                    st.info(f"💾 서버에 총 **{len(messages)}개**의 메시지 메모리가 존재합니다.")
                    for msg in messages:
                        with st.chat_message(msg.get("role", "unknown")):
                            st.write(msg.get("content"))
                st.json(data)

elif choice == "⚡ 3. Runs (에이전트 실행 및 관제)":
    st.title("⚡ Runs API")
    st.write("실제로 인공지능 에이전트를 가동시키는 핵심 관제탑입니다.")
    
    if not st.session_state.agent_id:
        st.warning("⚠️ 먼저 '🤖 1. Agents' 메뉴에서 에이전트를 선택해주세요.")
        st.stop()

    # 채팅 히스토리 표시 (Thread ID가 있을 경우)
    if st.session_state.thread_id:
        st.subheader(f"💬 Thread: {st.session_state.thread_id} 의 대화 내역")
        res = requests.get(f"{base_url}/threads/{st.session_state.thread_id}")
        data, status = safe_json(res)
        if status == 200:
            history = data.get("messages", [])
            for msg in history:
                role = msg.get("role", "user")
                content = msg.get("content", "")
                tool_calls = msg.get("tool_calls", [])
                
                with st.chat_message(role):
                    if content:
                        st.markdown(content)
                    
                    # 도구 호출(Tool Calls) 표시
                    if tool_calls:
                        for tc in tool_calls:
                            t_name = tc.get("name") or tc.get("function", {}).get("name")
                            t_args = tc.get("args") or tc.get("function", {}).get("arguments")
                            
                            st.caption(f"🛠️ **도구 호출:** `{t_name}`")
                            with st.expander("입력 파라미터 확인"):
                                st.write(t_args)
                    
                    # 도구 실행 결과(Tool Role) 표시
                    if role == "tool":
                        st.caption(f"📥 **도구 실행 결과** (ID: `{msg.get('tool_call_id')}`)")
                        with st.expander("상세 결과 보기"):
                            try:
                                st.json(json.loads(content))
                            except:
                                st.write(content)
            # 스크롤 최하단 이동을 위한 Anchor
            st.markdown('<div id="chat-bottom"></div>', unsafe_allow_html=True)
            
            # JavaScript를 이용한 자동 스크롤 (메시지가 업데이트될 때마다 실행됨)
            st.components.v1.html(
                """
                <script>
                    var scroller = window.parent.document.getElementById("chat-bottom");
                    if (scroller) {
                        scroller.scrollIntoView({behavior: "smooth"});
                    }
                </script>
                """,
                height=0
            )
        else:
            st.error("스레드 내역을 불러오지 못했습니다. ID가 유효한지 확인하세요.")

    st.divider()
    
    tab1, tab2 = st.tabs(["[POST] /runs/wait (🚀 Chat)", "[POST] /runs (🔧 Async)"])
    
    with tab1:
        st.subheader("새로운 메시지 보내기")
        user_input = st.text_input("메시지 입력", placeholder="예: 한진호가 보내온 메일 목록을 보여줘", key="chat_input_box")
        
        col1, col2 = st.columns([1, 4])
        with col1:
            run_btn = st.button("전송 (Run) ✈️")
        
        if run_btn and user_input:
            payload = {
                "agent_id": st.session_state.agent_id,
                "thread_id": st.session_state.thread_id,
                "messages": [{"role": "user", "content": user_input}]
            }
            
            st.write("**요청 Payload:**")
            st.code(json.dumps(payload, indent=2), language="json")
            
            # API 호출 결과를 담을 공간
            api_state = {"res": None, "error": None, "done": False}
            
            def call_api(url, payload, state):
                try:
                    state["res"] = requests.post(url, json=payload, timeout=150)
                except Exception as e:
                    state["error"] = str(e)
                finally:
                    state["done"] = True

            # 스레드로 실행
            api_url = f"{base_url}/runs/wait"
            t = threading.Thread(target=call_api, args=(api_url, payload, api_state))
            t.start()
            
            # 진행 상태 표시 및 실시간 로그 업데이트
            status_text = st.empty()
            with status_text:
                st.info("Zio 에이전트가 생각 중입니다... (사이드바에서 실시간 로그 확인 가능) ⏳")

            # API가 완료될 때까지 루프를 돌며 사이드바 로그를 강제로 업데이트
            # (Streamlit은 스크립트가 실행 중일 때 placeholder를 바꿔서 화면을 갱신할 수 있음)
            while not api_state["done"]:
                # 사이드바 로그 영역 업데이트 (미리 정의된 placeholder가 있다면 좋지만, 
                # 여기서는 사이드바 영역에 다시 덮어쓰는 방식을 시뮬레이션하거나 
                # 단순히 대기하면서 가끔 rerun 유도 가능. 
                # 하지만 placeholder 방식이 가장 깔끔함)
                with sse_container.container(height=350):
                    current_logs = list(sse_log.logs)
                    for entry in reversed(current_logs):
                        st.caption(entry)
                time.sleep(0.5)

            # 결과 처리
            status_text.empty()
            if api_state["error"]:
                st.error(f"통신 중 오류: {api_state['error']}")
            elif api_state["res"] is not None:
                data, status = safe_json(api_state["res"])
                if status == 200:
                    st.success("응답 완료!")
                    messages = data.get("messages", [])
                    if messages:
                        # 이번 턴에 발생한 모든 메시지 표시
                        for msg in messages:
                            role = msg.get("role", "user")
                            content = msg.get("content", "")
                            tool_calls = msg.get("tool_calls", [])
                            
                            with st.chat_message(role):
                                if content:
                                    st.markdown(content)
                                if tool_calls:
                                    for tc in tool_calls:
                                        # LangChain 표준 형식: name, args 가 상위에 있음
                                        t_name = tc.get("name") or tc.get("function", {}).get("name")
                                        t_args = tc.get("args") or tc.get("function", {}).get("arguments")
                                        
                                        st.caption(f"🛠️ **도구 호출:** `{t_name}`")
                                        with st.expander("파라미터 확인"):
                                            st.write(t_args)
                                if role == "tool":
                                    st.caption("📥 **도구 결과**")
                                    st.write(content)
                    st.json(data)
                    # 대화가 끝났으므로 페이지 리셋 (히스토리 반영)
                    st.rerun()
                else:
                    st.error(f"오류 발생 (HTTP {status})")
                    st.json(data)

    with tab2:
        st.subheader("백그라운드 실행 및 폴링")
        st.write("요청을 던진 후, 영수증(run_id)을 가지고 상태를 주기적으로 확인합니다.")
        
        async_input = st.text_input("메시지 입력", placeholder="예: 한진호 메일 요약해줘 (비동기)", key="async_input_box")
        async_run_btn = st.button("비동기 실행 (Async Run) ⚙️")

        if async_run_btn and async_input:
            payload = {
                "agent_id": st.session_state.agent_id,
                "thread_id": st.session_state.thread_id,
                "messages": [{"role": "user", "content": async_input}]
            }
            
            # 1. 비동기 실행 요청 (POST /runs)
            with st.status("🚀 비동기 요청 전송 중...", expanded=True) as status:
                res = requests.post(f"{base_url}/runs", json=payload)
                data, code = safe_json(res)
                
                if code != 200:
                    st.error(f"요청 실패: {data}")
                else:
                    run_id = data.get("run_id")
                    st.write(f"✅ 발급된 Run ID: `{run_id}`")
                    
                    # 2. 결과 폴링 (Polling)
                    finished = False
                    while not finished:
                        time.sleep(2)
                        st.write("🕵️ 상태 확인 중...")
                        
                        poll_res = requests.get(f"{base_url}/runs/{run_id}")
                        poll_data, poll_code = safe_json(poll_res)
                        
                        if poll_code != 200:
                            st.error("상태 확인 실패")
                            break
                            
                        current_status = poll_data.get("status")
                        st.write(f"현재 상태: **{current_status}**")
                        
                        if current_status in ["success", "failed", "completed"]:
                            finished = True
                            if current_status == "success":
                                status.update(label="✅ 비동기 작업 완료!", state="complete", expanded=False)
                                st.success("작업이 완료되었습니다.")
                                
                                # 최종 답변 표시
                                messages = poll_data.get("messages", [])
                                if messages:
                                    ai_msgs = [m for m in messages if m.get("role") in ["assistant", "ai"]]
                                    if ai_msgs:
                                        with st.chat_message("assistant"):
                                            st.markdown(ai_msgs[-1].get("content", ""))
                                st.json(poll_data)
                            else:
                                status.update(label="❌ 비동기 작업 실패", state="error")
                                st.error(f"에러 발생: {poll_data}")
            
            if st.session_state.thread_id:
                  st.rerun()

elif choice == "💾 4. Store (상태 및 지식 보관)":
    st.title("💾 Store API")
    st.write("오케스트레이터와 에이전트 간의 '장기 기억' 또는 '공유 폴더' 역할을 수행합니다.")
    
    tab1, tab2, tab3 = st.tabs(["[POST] /store/items/search (🔍 Search)", "[PUT] /store/items (➕ Put)", "[GET] /store/items (🎯 Get)"])
    
    with tab1:
        st.subheader("전역 상태 목록 검색")
        ns_prefix = st.text_input("Namespace Prefix (쉼표 구분)", value="agent, memos")
        search_all = st.checkbox("전체 데이터 보기 (모든 Namespace)")
        
        if st.button("Search Store"):
            ns_list = [] if search_all else [n.strip() for n in ns_prefix.split(",") if n.strip()]
            
            with st.spinner("Store 검색 중..."):
                res = requests.post(f"{base_url}/store/items/search", json={
                    "namespace_prefix": ns_list,
                    "limit": 100
                })
                data, status = safe_json(res)
                
                if status == 200:
                    items = data.get("items", [])
                    st.info(f"총 {len(items)}개의 아이템이 발견되었습니다.")
                    for item in items:
                        if not item: continue
                        key_name = item.get('key', 'Unknown')
                        ns_name = " -> ".join(item.get('namespace', []))
                        with st.expander(f"🔑 {key_name} (NS: {ns_name})"):
                            val = item.get("value")
                            if isinstance(val, (dict, list)):
                                st.json(val)
                            else:
                                st.write(val)
                            st.caption(f"Updated: {item.get('updated_at')}")
                else:
                    st.error(f"검색 실패 (HTTP {status})")
                    st.json(data)

    with tab2:
        st.subheader("새로운 데이터 보관")
        ns_input = st.text_input("Namespace (쉼표 구분)", value="user,settings")
        key_input = st.text_input("Key", value="preferred_language")
        val_input = st.text_area("Value (JSON)", value='{"lang": "ko", "theme": "dark"}')
        
        if st.button("저장하기 (PUT)"):
            try:
                ns_list = [n.strip() for n in ns_input.split(",") if n.strip()]
                json_val = json.loads(val_input)
                res = requests.put(f"{base_url}/store/items", json={
                    "namespace": ns_list,
                    "key": key_input,
                    "value": json_val
                })
                if res.status_code == 204:
                    st.success(f"✅ '{key_input}' 데이터가 성공적으로 저장되었습니다.")
                else:
                    st.error(f"저장 실패 (HTTP {res.status_code})")
            except Exception as e:
                st.error(f"입력값 오류: {e}")

    with tab3:
        st.subheader("특정 키 정보 가져오기")
        g_ns = st.text_input("Namespace (쉼표 구분)", value="user,settings", key="get_ns")
        g_key = st.text_input("Key", value="preferred_language", key="get_key")
        if st.button("조회하기 (GET)"):
            ns_list = [n.strip() for n in g_ns.split(",") if n.strip()]
            ns_str = "&namespace=".join(ns_list)
            url = f"{base_url}/store/items?key={g_key}"
            if ns_list: url += f"&namespace={ns_list[0]}" # 단순화된 GET (복수 NS는 Search 권장)
            
            res = requests.get(url)
            data, status = safe_json(res)
            st.write(f"**HTTP {status}**")
            st.json(data)
