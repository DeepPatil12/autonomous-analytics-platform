import asyncio
import os
import sys

# Ensure backend directory is in path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.models.mongo_models import (
    User, Workspace, Analysis, ChatMessage,
    create_user, get_user_by_email,
    create_workspace, get_workspaces_for_user,
    store_analysis, get_analyses_for_workspace,
    store_chat_message, get_chat_session,
    init_indexes, close_database
)

async def run_test():
    print("Initializing DB...")
    await init_indexes()

    print("\n--- 1. Testing User Creation ---")
    user = User(
        name="Test Auto",
        email="test_auto@example.com",
        password_hash="mock_hash"
    )
    user_id = await create_user(user)
    print(f"Created User ID: {user_id}")
    
    fetched_user = await get_user_by_email("test_auto@example.com")
    assert fetched_user is not None
    print(f"Verified User in DB: {fetched_user['email']}")

    print("\n--- 2. Testing Workspace Creation ---")
    ws = Workspace(
        user_id=user_id,
        name="Auto Testing Workspace",
        description="Workspace to test MongoDB restructure"
    )
    ws_id = await create_workspace(ws)
    print(f"Created Workspace ID: {ws_id}")

    fetched_ws = await get_workspaces_for_user(user_id)
    assert len(fetched_ws) > 0
    print(f"Verified Workspaces for User: {[w['name'] for w in fetched_ws]}")

    print("\n--- 3. Testing Analysis Creation ---")
    analysis = Analysis(
        workspace_id=ws_id,
        analysis_type="financial",
        uploaded_file={"name": "q3_report.csv", "size": 1024},
        results={"summary": "Sales increased 15%"}
    )
    analysis_id = await store_analysis(analysis)
    print(f"Stored Analysis ID: {analysis_id}")
    
    fetched_analysis = await get_analyses_for_workspace(ws_id)
    assert len(fetched_analysis) > 0
    print(f"Verified Analyses for Workspace: {fetched_analysis[0]['uploaded_file']['name']}")

    print("\n--- 4. Testing Chat Message Logic ---")
    msg1 = ChatMessage(role="user", content="What were the Q3 sales?")
    msg2 = ChatMessage(role="assistant", content="Sales increased 15% to $50M.")
    
    sess_id = await store_chat_message(ws_id, msg1, session_id="test_session_xyz")
    await store_chat_message(ws_id, msg2, session_id=sess_id)
    print(f"Stored Chat messages in session: {sess_id}")
    
    chat_log = await get_chat_session(ws_id, sess_id)
    assert chat_log is not None
    assert len(chat_log["messages"]) == 2
    print(f"Verified Chat log retrieval: successfully mapped 2 messages.")

    print("\nAll DB interactions confirmed working as expected.")
    await close_database()

if __name__ == "__main__":
    asyncio.run(run_test())
