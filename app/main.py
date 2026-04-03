import argparse
import os
import sys
import json

from openai import OpenAI

# 🔐 Variables de entorno (API Key y endpoint)
API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    # 📥 1. Parsear input desde terminal
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)  # prompt del usuario
    args = p.parse_args()

    # ❌ Validación básica
    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    # 🤖 2. Crear cliente del LLM
    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    # 🧠 3. Enviar request al modelo
    chat = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5",
        messages=[
            {
                "role": "user",
                "content": args.p  # input del usuario
            }
        ],
        # 🛠️ 4. Definición de tools disponibles
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "Read",  # nombre de la tool
                    "description": "Read and return the contents of a file",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "file_path": {
                                "type": "string",
                                "description": "The path to the file to read",
                            }
                        },
                        "required": ["file_path"],  # parámetro obligatorio
                    },
                },
            }
        ],
    )

    # ❌ Validación de respuesta
    if not chat.choices or len(chat.choices) == 0:
        raise RuntimeError("no choices in response")

    # 🪵 Logs (stderr → no rompe tests)
    print("Logs from your program will appear here!", file=sys.stderr)

    # 📦 5. Extraer mensaje del LLM
    message = chat.choices[0].message

    # 🔥 6. CASO IMPORTANTE: el LLM quiere usar una tool
    if message.tool_calls:
        # Iteramos por si hay múltiples tools (más escalable)
        for tool_call in message.tool_calls:

            function_name = tool_call.function.name

            # 🔄 Convertimos argumentos de string JSON → dict Python
            try:
                arguments = json.loads(tool_call.function.arguments)
            except json.JSONDecodeError:
                print("Invalid JSON arguments")
                continue

            # 🛠️ Ejecutamos la tool "Read"
            if function_name == "Read":
                file_path = arguments.get("file_path")

                # ❌ Validación
                if not file_path:
                    print("Missing file_path argument")
                    continue

                # 📂 Intentamos leer el archivo
                try:
                    with open(file_path, "r") as f:
                        content = f.read()

                    # ✅ Output final (esto evalúa el tester)
                    print(content)

                except FileNotFoundError:
                    print("File not found")

                except Exception as e:
                    print(f"Error reading file: {e}")

    # 🧠 7. CASO NORMAL: el LLM responde texto
    else:
        # Puede ser None en algunos casos → fallback seguro
        if message.content:
            print(message.content)


# 🚀 Entry point
if __name__ == "__main__":
    main()