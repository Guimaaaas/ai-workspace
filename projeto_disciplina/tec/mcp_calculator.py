#!/usr/bin/env python3
"""Example: Calculator MCP Server.

This example demonstrates how to create an in-process MCP server with
calculator tools using the Claude Code Python SDK.

Unlike external MCP servers that require separate processes, this server
runs directly within your Python application, providing better performance
and simpler deployment.
"""

import asyncio
from typing import Any

from claude_agent_sdk import (
    ClaudeAgentOptions,
    create_sdk_mcp_server,
    tool,
)

# Define calculator tools using the @tool decorator


@tool("add", "Add two numbers", {"a": float, "b": float})
async def add_numbers(args: dict[str, Any]) -> dict[str, Any]:
    """Add two numbers together."""
    result = args["a"] + args["b"]
    return {
        "content": [{"type": "text", "text": f"{args['a']} + {args['b']} = {result}"}]
    }


@tool("subtract", "Subtract one number from another", {"a": float, "b": float})
async def subtract_numbers(args: dict[str, Any]) -> dict[str, Any]:
    """Subtract b from a."""
    result = args["a"] - args["b"]
    return {
        "content": [{"type": "text", "text": f"{args['a']} - {args['b']} = {result}"}]
    }


@tool("multiply", "Multiply two numbers", {"a": float, "b": float})
async def multiply_numbers(args: dict[str, Any]) -> dict[str, Any]:
    """Multiply two numbers."""
    result = args["a"] * args["b"]
    return {
        "content": [{"type": "text", "text": f"{args['a']} × {args['b']} = {result}"}]
    }


@tool("divide", "Divide one number by another", {"a": float, "b": float})
async def divide_numbers(args: dict[str, Any]) -> dict[str, Any]:
    """Divide a by b."""
    if args["b"] == 0:
        return {
            "content": [
                {"type": "text", "text": "Error: Division by zero is not allowed"}
            ],
            "is_error": True,
        }

    result = args["a"] / args["b"]
    return {
        "content": [{"type": "text", "text": f"{args['a']} ÷ {args['b']} = {result}"}]
    }


@tool("sqrt", "Calculate square root", {"n": float})
async def square_root(args: dict[str, Any]) -> dict[str, Any]:
    """Calculate the square root of a number."""
    n = args["n"]
    if n < 0:
        return {
            "content": [
                {
                    "type": "text",
                    "text": f"Error: Cannot calculate square root of negative number {n}",
                }
            ],
            "is_error": True,
        }

    import math

    result = math.sqrt(n)
    return {"content": [{"type": "text", "text": f"√{n} = {result}"}]}


@tool("power", "Raise a number to a power", {"base": float, "exponent": float})
async def power(args: dict[str, Any]) -> dict[str, Any]:
    """Raise base to the exponent power."""
    result = args["base"] ** args["exponent"]
    return {
        "content": [
            {"type": "text", "text": f"{args['base']}^{args['exponent']} = {result}"}
        ]
    }


# tec: o que a saída guarda para montar a ficha do laudo depois de cada pergunta
contas_da_calculadora = []  # resultado de cada conta feita pela calculadora
tools_fora_do_escopo = []  # tools do sistema que o agente tentou usar
_pedidos_a_calculadora = {}  # id do pedido -> nome da tool


def display_message(msg):
    """Display message content in a clean format."""
    from claude_agent_sdk import (
        AssistantMessage,
        ResultMessage,
        SystemMessage,
        TextBlock,
        ToolResultBlock,
        ToolUseBlock,
        UserMessage,
    )

    if isinstance(msg, UserMessage):
        for block in msg.content:
            if isinstance(block, TextBlock):
                print(f"User: {block.text}")
            elif isinstance(block, ToolResultBlock):
                print(
                    f"Tool Result: {block.content[:100] if block.content else 'None'}..."
                )
                # tec: guarda o resultado só se veio da calculadora
                if block.tool_use_id in _pedidos_a_calculadora and block.content:
                    for parte in block.content:
                        if isinstance(parte, dict) and parte.get("type") == "text":
                            contas_da_calculadora.append(parte["text"])
    elif isinstance(msg, AssistantMessage):
        for block in msg.content:
            if isinstance(block, TextBlock):
                print(f"Texto do modelo (não conferido): {block.text}")  # tec
            elif isinstance(block, ToolUseBlock):
                # tec: separa a calculadora das tools do sistema
                if block.name.startswith("mcp__calc__"):
                    _pedidos_a_calculadora[block.id] = block.name
                    print(f"Conta pedida à calculadora: {block.name}")
                else:
                    tools_fora_do_escopo.append(block.name)
                    print(f"Tool fora do escopo (não é conta): {block.name}")
                # Show tool inputs for calculator
                if block.input:
                    print(f"  Input: {block.input}")
    elif isinstance(msg, SystemMessage):
        # Ignore system messages
        pass
    elif isinstance(msg, ResultMessage):
        print("Result ended")
        if msg.total_cost_usd:
            print(f"Cost: ${msg.total_cost_usd:.6f}")


async def main():
    """Run example calculations using the SDK MCP server with streaming client."""
    from claude_agent_sdk import ClaudeSDKClient

    # Create the calculator server with all tools
    calculator = create_sdk_mcp_server(
        name="calculator",
        version="2.0.0",
        tools=[
            add_numbers,
            subtract_numbers,
            multiply_numbers,
            divide_numbers,
            square_root,
            power,
        ],
    )

    # Configure Claude to use the calculator server with allowed tools
    # Pre-approve all calculator MCP tools so they can be used without permission prompts
    options = ClaudeAgentOptions(
        mcp_servers={"calc": calculator},
        allowed_tools=[
            "mcp__calc__add",
            "mcp__calc__subtract",
            "mcp__calc__multiply",
            "mcp__calc__divide",
            "mcp__calc__sqrt",
            "mcp__calc__power",
        ],
    )

    # Example prompts to demonstrate calculator usage
    # tec: entrada trocada por um imóvel real do piloto do Chão Público
    # (dados abertos do IPTU do Recife, 2026, consultados em 25/11/2026)
    nome_imovel = "Fábrica do Pilar, Av. Militar, 84, Bairro do Recife, Recife (PE)"
    fonte = "dados abertos do IPTU 2026, Prefeitura do Recife, consulta de 25/11/2026"
    imovel = (
        f"{nome_imovel}. IPTU 2026 ({fonte}): valor venal "
        "R$ 5.523.121,95; IPTU cobrado R$ 110.462,44; regime Normal. "
    )
    prompts = [
        imovel + "Qual a alíquota efetiva do IPTU? Use a calculadora.",
        imovel + "Pelo IPTU progressivo do Estatuto da Cidade (art. 7º: a "
        "alíquota de cada ano não excede o dobro da anterior, com máximo de "
        "15%), qual o máximo que poderia ser cobrado no 5º ano, com o mesmo "
        "valor venal? Use a calculadora.",
        imovel + "Escreva 3 linhas de laudo para um movimento de moradia com "
        "esses números, dizendo de onde vem cada um.",
    ]

    for prompt in prompts:
        print(f"\n{'=' * 50}")
        print(f"Pergunta sobre o imóvel: {prompt}")  # tec
        print(f"{'=' * 50}")
        contas_da_calculadora.clear()  # tec
        tools_fora_do_escopo.clear()  # tec

        async with ClaudeSDKClient(options=options) as client:
            await client.query(prompt)

            async for message in client.receive_response():
                display_message(message)

        # tec: ficha do laudo montada pelo código, não pelo modelo
        print("\n--- ficha do laudo (montada pelo código) ---")
        print(f"Imóvel: {nome_imovel}")
        print(f"Fonte dos dados: {fonte}")
        if contas_da_calculadora:
            print("Contas conferidas pela calculadora:")
            for conta in contas_da_calculadora:
                print(f"  - {conta}")
        else:
            print("Contas conferidas pela calculadora: nenhuma "
                  "(os números do texto acima não foram conferidos)")
        if tools_fora_do_escopo:
            print(f"Tools fora do escopo tentadas: {', '.join(tools_fora_do_escopo)}")


if __name__ == "__main__":
    asyncio.run(main())
