import os
import sys
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

class ChatAgent:
    def __init__(self, model="openrouter/free", max_turns=5):
        self.model = model
        self.max_turns = max_turns
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=os.environ.get("OPENROUTER_API_KEY"),
        )
        self.system_prompt = {"role": "system", "content": "You are a helpful, concise AI assistant."}
        self.messages = []

    def reset(self):
        self.messages = []
        print("\n[System] History cleared.\n")

    def compact(self):
        if not self.messages:
            print("\n[System] Nothing to compact.\n")
            return
        print("\n[System] Compacting history...\n")
        summary_prompt = [
            self.system_prompt,
            {"role": "user",
             "content": f"Summarise this conversation densely, keeping every detail needed to continue it: {self.messages}"},
        ]
        try:
            resp = self.client.chat.completions.create(model=self.model, messages=summary_prompt)
            summary = resp.choices[0].message.content
            # collapse the whole history into one note so future turns stay cheap
            self.messages = [{"role": "user", "content": "Earlier conversation summary: " + summary}]
            print("[System] Done.\n")
        except Exception as e:
            print(f"[Error] Compaction failed: {e}")

    def call_model(self, messages, stream=False):
        # single place that hits the API, so model/endpoint stays swappable
        return self.client.chat.completions.create(model=self.model, messages=messages, stream=stream)

    def get_response(self, user_input):
        self.messages.append({"role": "user", "content": user_input})

        # one turn = user + assistant, so the cap is max_turns * 2
        if len(self.messages) > self.max_turns * 2:
            self.compact()
            # the live turn got swept into the summary, so put it back
            self.messages.append({"role": "user", "content": user_input})

        api_messages = [self.system_prompt] + self.messages
        try:
            response = self.call_model(api_messages, stream=True)
            print("[MODEL] ", end="", flush=True)
            full_reply = ""
            for chunk in response:
                if chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    print(content, end="", flush=True)
                    full_reply += content
            print("\n")
            self.messages.append({"role": "assistant", "content": full_reply})
        except Exception as e:
            print(f"\n[Error] API call failed: {e}")
            self.messages.pop()  # drop the turn we couldn't answer

def main():
    if not os.environ.get("OPENROUTER_API_KEY"):
        print("Error: OPENROUTER_API_KEY not found. Add it to a .env file.")
        sys.exit(1)

    print("=== CSOT GenAI/Agentic Track - Week 1 ===")
    models = {
        "1": "openrouter/free",                          # default, routes around throttling
        "2": "meta-llama/llama-3.3-70b-instruct:free",
        "3": "deepseek/deepseek-r1:free",
    }
    for k, v in models.items():
        print(f"{k}. {v}")
    choice = input("Select a model [default: 1]: ").strip()
    selected_model = models.get(choice, models["1"])

    agent = ChatAgent(model=selected_model, max_turns=4)
    print(f"\nChat started with {selected_model}.")
    print("Commands: /compact, /reset, exit, quit\n")

    while True:
        try:
            user_input = input("[YOU] ")
            if not user_input.strip():
                continue
            cmd = user_input.lower().strip()
            if cmd in ("exit", "quit"):
                print("Goodbye!")
                break
            elif cmd == "/reset":
                agent.reset()
            elif cmd == "/compact":
                agent.compact()
            else:
                agent.get_response(user_input)
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break

if __name__ == "__main__":
    main()