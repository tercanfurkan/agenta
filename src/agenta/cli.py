"""Interactive CLI entry point for the incident response agent."""

import sys

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from agenta.agent import build_model, create_mcp_client, get_local_tools
from agenta.config import Settings
from agenta.system_prompt import SYSTEM_PROMPT

console = Console()


def print_banner():
    console.print(
        Panel(
            "[bold]DevOps Incident Response Agent[/bold]\n"
            "Powered by AWS Bedrock AgentCore\n\n"
            "Type your question or describe an incident to investigate.\n"
            "Type [bold]quit[/bold] or [bold]exit[/bold] to leave.",
            title="agenta",
            border_style="blue",
        )
    )


def run_agent_loop(settings: Settings):
    """Main interactive loop connecting to Gateway and processing user input."""
    from strands import Agent

    model = build_model(settings)
    local_tools = get_local_tools(settings)

    if settings.gateway_url:
        mcp_client = create_mcp_client(settings)
        console.print("[dim]Connecting to AgentCore Gateway...[/dim]")
        mcp_client.__enter__()
        tools = [mcp_client, *local_tools]
    else:
        mcp_client = None
        console.print(
            "[yellow]No AGENTA_GATEWAY_URL set — running with local tools only.[/yellow]"
        )
        tools = local_tools

    try:
        agent = Agent(
            model=model,
            tools=tools,
            system_prompt=SYSTEM_PROMPT,
        )

        if settings.gateway_url:
            console.print("[green]Connected. Tools discovered from Gateway.[/green]")

        while True:
            try:
                user_input = console.input("\n[bold blue]you>[/bold blue] ").strip()
            except (EOFError, KeyboardInterrupt):
                console.print("\n[dim]Goodbye.[/dim]")
                break

            if not user_input:
                continue
            if user_input.lower() in ("quit", "exit"):
                console.print("[dim]Goodbye.[/dim]")
                break

            console.print()
            try:
                result = agent(user_input)
                response_text = str(result.message.get("content", [{}])[0].get("text", ""))
                if response_text:
                    console.print(Markdown(response_text))
            except Exception as e:
                console.print(f"[red]Error: {e}[/red]")

    finally:
        if mcp_client is not None:
            try:
                mcp_client.__exit__(None, None, None)
            except Exception:
                pass


def main():
    """CLI entry point."""
    try:
        settings = Settings()
    except Exception as e:
        console.print(f"[red]Configuration error: {e}[/red]")
        sys.exit(1)

    print_banner()

    if settings.dangerous_mode:
        console.print(
            "[bold red]WARNING: Dangerous mode enabled. "
            "Destructive actions will proceed without extra safety checks.[/bold red]\n"
        )

    run_agent_loop(settings)


if __name__ == "__main__":
    main()
