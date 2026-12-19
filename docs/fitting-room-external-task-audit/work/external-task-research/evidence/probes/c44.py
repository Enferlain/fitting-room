from pydantic_ai import Agent, ModelRetry, RunContext
from pydantic_ai.models.function import FunctionModel
from pydantic_ai.messages import ModelResponse,TextPart,ToolCallPart

def provider(messages,_info):
    # This fake provider performs one initial tool call and one retry per run.
    history=[p for m in messages for p in m.parts if isinstance(p,ToolCallPart)]
    if len(history)<2:
        return ModelResponse(parts=[ToolCallPart("lookup",{"key":"ok"},f"call-{len(history)}")])
    return ModelResponse(parts=[TextPart("done")])

agent=Agent(FunctionModel(provider),deps_type=list)
@agent.tool
def lookup(ctx:RunContext[list],key:str)->str:
    ctx.deps.append((ctx.retry,ctx.max_retries))
    if ctx.retry==0:
        raise ModelRetry("retry")
    return key
for maximum in (1,2):
    trace=[]
    out=agent.run_sync("fixture",deps=trace,retries={"tools":maximum})
    print(maximum,trace,out.output)
