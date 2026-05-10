
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from api.models import QueryRequest, AnswerRequest

router = APIRouter()

@router.post("/query")
async def query(req: QueryRequest):
    try:
        from retrieval.hybrid_retriever import hybrid_retrieve
        results = hybrid_retrieve(query=req.query, project_id=req.project_id, top_k=req.top_k)
        return {"project_id": req.project_id, "query": req.query, "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/answer")
async def answer(req: AnswerRequest):
    try:
        from retrieval.hybrid_retriever import hybrid_retrieve
        from langchain_openai import ChatOpenAI
        from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
        total_prompt_t = 0
        total_comp_t = 0

        active_query = req.query
        if req.history:
            ctx_prompt = (
                "Given a chat history and the latest user question which might reference context in the chat history, "
                "formulate a standalone question which can be understood without the chat history. "
                "Do NOT answer the question, just reformulate it if needed and otherwise return it as is."
            )
            ctx_msgs = [SystemMessage(content=ctx_prompt)]
            for m in req.history[-30:]:
                if m.get("role") == "user":
                    ctx_msgs.append(HumanMessage(content=m.get("content", "")))
                elif m.get("role") == "assistant":
                    ctx_msgs.append(AIMessage(content=m.get("content", "")))
            ctx_msgs.append(HumanMessage(content=req.query))

            ctx_res = llm.invoke(ctx_msgs)
            active_query = ctx_res.content

            cu = ctx_res.response_metadata.get("token_usage", {})
            total_prompt_t += cu.get("prompt_tokens", 0)
            total_comp_t   += cu.get("completion_tokens", 0)

        results = hybrid_retrieve(query=active_query, project_id=req.project_id, top_k=req.top_k)

        from db.mongo import list_project_files
        import os

        pfiles = list_project_files(req.project_id)
        file_info = []
        for f in pfiles:
            stype = f.get("source_type", "")
            fname = f.get("filename", "").lower()
            if stype in ("csv", "json", "sql", "excel") or fname.endswith(('.csv', '.json', '.xlsx', '.xls')):
                file_info.append(f"- {f.get('filename')} (Path: {os.path.abspath(f.get('source_path'))})")

        file_notice = ""

        context_parts = []
        for i, r in enumerate(results):
            text = (r.get("content") or "").strip()
            src  = r.get("metadata", {}).get("source", "Unknown")
            context_parts.append(f"--- Document [{i+1}] ({src}) ---\n{text}\n")
        if not results and not file_info:
            all_files = list_project_files(req.project_id)
            if all_files:
                sources = ", ".join(
                    f.get("filename") or f.get("source_path", "unknown") for f in all_files[:10]
                )
                context_parts.append(
                    f"--- Project Contents ---\n"
                    f"This project contains the following sources: {sources}.\n"
                    f"However, none of them closely matched the current query.\n"
                )
            else:
                context_parts.append(
                    "--- Project Contents ---\n"
                    "No documents have been added to this project yet.\n"
                )

        context_str = "\n".join(context_parts)

        sys_msg = req.system_prompt or (
            "You are an analytical AI assistant. Answer the user's question based on the provided documents or by writing Python code to analyze data files. "
            "If the documents don't directly address the question, do NOT say you have no information. "
            "Instead, briefly acknowledge what topics or sources ARE available in the project, "
            "and suggest a related question the user could ask that you could answer. "
            "Cite documents by number, e.g., [1]. Format data, charts, and lists using Markdown.\n"
        )
        user_msg = f"DOCUMENTS:\n{context_str}{file_notice}\n\nUSER QUESTION:\n{req.query}"

        from langchain_experimental.tools import PythonREPLTool
        from langchain_core.messages import ToolMessage

        tools = [PythonREPLTool()]
        llm_with_tools = llm.bind_tools(tools)

        messages = [SystemMessage(content=sys_msg)]
        if req.history:
            for m in req.history[-10:]:
                if m.get("role") == "user":
                    messages.append(HumanMessage(content=m.get("content", "")))
                elif m.get("role") == "assistant":
                    messages.append(AIMessage(content=m.get("content", "")))
        messages.append(HumanMessage(content=user_msg))

        for _ in range(5):
            response = llm_with_tools.invoke(messages)

            usage = response.response_metadata.get("token_usage", {})
            total_prompt_t += usage.get("prompt_tokens", 0)
            total_comp_t   += usage.get("completion_tokens", 0)

            if not response.tool_calls:
                break

            messages.append(response)
            repl = PythonREPLTool()
            for tc in response.tool_calls:
                try:
                    res = repl.invoke(tc["args"])
                    if not str(res).strip():
                        res = "Command executed successfully, but produced no stdout. Remember to use print()!"
                except Exception as e:
                    res = f"Error: {e}"
                messages.append(ToolMessage(content=str(res), tool_call_id=tc["id"]))

        total_tokens = total_prompt_t + total_comp_t
        cost_usd = (total_prompt_t * 0.150 / 1_000_000) + (total_comp_t * 0.600 / 1_000_000)

        from db.mongo import increment_project_usage
        increment_project_usage(req.project_id, total_tokens, cost_usd)

        return {
            "project_id": req.project_id,
            "query": req.query,
            "answer": response.content,
            "citations": results,
            "usage_usd": cost_usd
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/answer/stream")
async def answer_stream(req: AnswerRequest):
    import json as _json
    from retrieval.hybrid_retriever import hybrid_retrieve
    from langchain_openai import ChatOpenAI
    from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

    async def event_gen():
        try:
            llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, streaming=True)
            total_prompt_t = 0
            total_comp_t = 0

            active_query = req.query

            if req.history:
                ctx_prompt = (
                    "Given a chat history and the latest user question which might reference context "
                    "in the chat history, formulate a standalone question which can be understood without "
                    "the chat history. Do NOT answer the question, just reformulate if needed."
                )
                ctx_msgs = [SystemMessage(content=ctx_prompt)]
                for m in req.history[-30:]:
                    role = m.get("role")
                    content = m.get("content", "")
                    if role == "user":
                        ctx_msgs.append(HumanMessage(content=content))
                    elif role == "assistant":
                        ctx_msgs.append(AIMessage(content=content))
                ctx_msgs.append(HumanMessage(content=req.query))

                non_stream_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
                ctx_res = non_stream_llm.invoke(ctx_msgs)
                active_query = ctx_res.content
                cu = ctx_res.response_metadata.get("token_usage", {})
                total_prompt_t += cu.get("prompt_tokens", 0)
                total_comp_t   += cu.get("completion_tokens", 0)

            results = hybrid_retrieve(query=active_query, project_id=req.project_id, top_k=req.top_k)

            from db.mongo import list_project_files, increment_project_usage
            import os

            pfiles = list_project_files(req.project_id)
            file_info = []
            for f in pfiles:
                stype = f.get("source_type", "")
                fname = f.get("filename", "").lower()
                if stype in ("csv", "json", "sql", "excel") or fname.endswith(('.csv', '.json', '.xlsx', '.xls')):
                    file_info.append(f"- {f.get('filename')} (Path: {os.path.abspath(f.get('source_path'))})")

            file_notice = ""

            context_parts = []
            for i, r in enumerate(results):
                text = (r.get("content") or "").strip()
                src  = r.get("metadata", {}).get("source", "Unknown")
                context_parts.append(f"--- Document [{i+1}] ({src}) ---\n{text}\n")
            if not results and not file_info:
                all_files = list_project_files(req.project_id)
                if all_files:
                    sources = ", ".join(
                        f.get("filename") or f.get("source_path", "unknown") for f in all_files[:10]
                    )
                    context_parts.append(
                        f"--- Project Contents ---\n"
                        f"This project contains the following sources: {sources}.\n"
                        f"However, none of them closely matched the current query.\n"
                    )
                else:
                    context_parts.append(
                        "--- Project Contents ---\n"
                        "No documents have been added to this project yet.\n"
                    )

            context_str = "\n\n".join(context_parts)

            sys_msg = req.system_prompt or (
                "You are an analytical AI assistant. Answer the user's question based on the provided documents or by writing Python code to analyze data files. "
                "If the documents don't directly address the question, do NOT say you have no information. "
                "Instead, briefly acknowledge what topics or sources ARE available in the project, "
                "and suggest a related question the user could ask that you could answer. "
                "Cite documents by number, e.g., [1]. Format data, charts, and lists using Markdown.\n"
            )
            user_msg = f"DOCUMENTS:\n{context_str}{file_notice}\n\nUSER QUESTION:\n{req.query}"

            from langchain_experimental.tools import PythonREPLTool
            from langchain_core.messages import ToolMessage
            import asyncio

            tools = [PythonREPLTool()]
            llm_with_tools = llm.bind_tools(tools)

            messages = [SystemMessage(content=sys_msg)]
            if req.history:
                for m in req.history[-10:]:
                    if m.get("role") == "user":
                        messages.append(HumanMessage(content=m.get("content", "")))
                    elif m.get("role") == "assistant":
                        messages.append(AIMessage(content=m.get("content", "")))
            messages.append(HumanMessage(content=user_msg))

            full_response = ""
            for _ in range(5):
                full_chunk = None
                async for chunk in llm_with_tools.astream(messages):
                    if full_chunk is None:
                        full_chunk = chunk
                    else:
                        full_chunk += chunk

                    if chunk.content:
                        full_response += chunk.content
                        yield f"data: {_json.dumps({'token': chunk.content, 'done': False})}\n\n"

                messages.append(full_chunk)

                if not full_chunk.tool_calls:
                    break

                repl = PythonREPLTool()
                for tc in full_chunk.tool_calls:
                    try:
                        res = await asyncio.to_thread(repl.invoke, tc["args"])
                        if not str(res).strip():
                            res = "Command executed successfully, but produced no stdout. Remember to use print()!"
                    except Exception as e:
                        res = f"Error: {e}"
                    messages.append(ToolMessage(content=str(res), tool_call_id=tc["id"]))

            prompt_est = len(user_msg.split()) * 1.4
            comp_est   = len(full_response.split()) * 1.4
            cost_est   = (prompt_est * 0.150 / 1_000_000) + (comp_est * 0.600 / 1_000_000)
            increment_project_usage(req.project_id, int(prompt_est + comp_est), cost_est)

            yield f"data: {_json.dumps({'token': '', 'done': True, 'usage_usd': cost_est})}\n\n"

        except Exception as e:
            yield f"data: {_json.dumps({'error': str(e), 'done': True})}\n\n"

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        }
    )
