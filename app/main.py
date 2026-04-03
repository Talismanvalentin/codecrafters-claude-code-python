import argparse
import json
import os
import sys
import subprocess  # 🔥 necesario para Bash

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    # 📥 Input
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    # 🧠 Historial de conversación
    messages = [{"role": "user", "content": args.p}]

    # 🛠️ Tools disponibles para el LLM
    tools = [
        # 🔵 READ
        {
            "type": "function",
            "function": {
                "name": "Read",
                "description": "Read and return the contents of a file",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "The path to the file to read",
                        }
                    },
                    "required": ["file_path"],
                },
            },
        },
        # 🔴 WRITE
        {
            "type": "function",
            "function": {
                "name": "Write",
                "description": "Write content to a file",
                "parameters": {
                    "type": "object",
                    "required": ["file_path", "content"],
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "The path of the file to write to"
                        },
                        "content": {
                            "type": "string",
                            "description": "The content to write to the file"
                        }
                    }
                }
            }
        },
        # 🟢 BASH (NUEVO)
        {
            "type": "function",
            "function": {
                "name": "Bash",
                "description": "Execute a shell command",
                "parameters": {
                    "type": "object",
                    "required": ["command"],
                    "properties": {
                        "command": {
                            "type": "string",
                            "description": "The command to execute"
                        }
                    }
                }
            }
        }
    ]

    print("Logs from your program will appear here!", file=sys.stderr)

    # 🔁 AGENT LOOP
    while True:
        chat = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages=messages,
            tools=tools,
        )

        message = chat.choices[0].message

        # 🧠 guardar respuesta del modelo
        messages.append({
            "role": "assistant",
            "content": message.content,
            "tool_calls": message.tool_calls
        })

        # 🛑 salida final (sin tools)
        if not message.tool_calls:
            if message.content:
                print(message.content)
            break

        # 🔧 ejecutar tools
        for tool_call in message.tool_calls:
            try:
                args_dict = json.loads(tool_call.function.arguments)
            except:
                continue

            # 🔵 READ
            if tool_call.function.name == "Read":
                file_path = args_dict.get("file_path")

                try:
                    with open(file_path, "r") as f:
                        result = f.read()
                except:
                    result = "Error reading file"

            # 🔴 WRITE
            elif tool_call.function.name == "Write":
                file_path = args_dict.get("file_path")
                content = args_dict.get("content")

                try:
                    with open(file_path, "w") as f:
                        f.write(content)
                    result = "File written successfully"
                except:
                    result = "Error writing file"

            # 🟢 BASH
            elif tool_call.function.name == "Bash":
                command = args_dict.get("command")

                try:
                    process = subprocess.run(
                        command,
                        shell=True,              # permite comandos complejos
                        capture_output=True,     # captura stdout/stderr
                        text=True
                    )

                    output = process.stdout + process.stderr

                    # si no hay output visible
                    result = output if output.strip() else "Command executed"

                except Exception as e:
                    result = str(e)

            # 🔁 devolver resultado al LLM
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result
            })


if __name__ == "__main__":
    main()