import os
import asyncio
import random
import json
import discord
from discord.ext import commands
from langchain_core.messages import HumanMessage, AIMessage

from config import DISCORD_TOKEN, MAX_HISTORY_LEN, ALBION_BLUE, ALBION_GOLD, ALBION_RED
from rag_manager import build_or_load_rag, get_all_docs_chunks
from quiz_components import QuizView
from langchain_groq import ChatGroq

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

rag_chain = None
user_chat_histories = {}


@bot.event
async def on_ready():
    global rag_chain
    print(f"✅ Zalogowano jako bot: {bot.user.name}")
    rag_chain = build_or_load_rag()
    print("⚔️ System gotowy! Czas na komendy.")


@bot.command(name="ask")
async def ask_rag(ctx, *, question: str):
    """Komenda !ask (Pytanie do bazy wiedzy RAG)"""
    if not rag_chain:
        await ctx.send("❌ Baza RAG nie jest załadowana.")
        return
    async with ctx.typing():
        try:
            user_id = ctx.author.id
            if user_id not in user_chat_histories:
                user_chat_histories[user_id] = []
            chat_history = user_chat_histories[user_id]

            loop = asyncio.get_running_loop()
            response = await loop.run_in_executor(
                None,
                lambda: rag_chain.invoke(
                    {"input": question, "chat_history": chat_history}
                ),
            )

            answer = response.get("answer", "Brak odpowiedzi.")
            sources = response.get("context", [])

            chat_history.append(HumanMessage(content=question))
            chat_history.append(AIMessage(content=answer))
            if len(chat_history) > MAX_HISTORY_LEN:
                user_chat_histories[user_id] = chat_history[-MAX_HISTORY_LEN:]

            source_names = set(
                os.path.basename(doc.metadata["source"]) for doc in sources
            )

            embed = discord.Embed(
                title="📚 Odpowiedź z bazy RAG",
                color=ALBION_BLUE,
                description=answer,
            )
            embed.add_field(
                name="📖 Źródła:",
                value=f"{', '.join(source_names) if source_names else 'Brak'}",
                inline=False,
            )
            embed.set_footer(
                text=f"Zapytanie od: {ctx.author.display_name}",
                icon_url=ctx.author.display_avatar.url,
            )

            await ctx.reply(embed=embed)
        except Exception as e:
            await ctx.send(f"❌ Błąd: {e}")


@bot.command(name="quiz")
async def launch_quiz(ctx):
    """Generuje unikalne pytanie quizowe na podstawie losowego pliku z bazy wiedzy"""
    chunks = get_all_docs_chunks()
    if not chunks:
        await ctx.send("❌ Baza wiedzy jest pusta. Nie mam z czego ułożyć quizu!")
        return

    await ctx.send(
        "🎲 *Inżynier AI układa trudne pytanie z wiedzy o Albionie... Proszę czekać...*"
    )

    async with ctx.typing():
        try:
            random_chunk = random.choice(chunks)
            context_text = random_chunk.page_content

            quiz_llm = ChatGroq(
                temperature=0.7,
                model_name="llama-3.1-8b-instant",
                model_kwargs={"response_format": {"type": "json_object"}},
            )

            quiz_prompt = (
                "Jesteś twórcą quizów do gry Albion Online. Na podstawie podanego niżej tekstu źródłowego stwórz jedno "
                "ciekawe i unikalne pytanie testowe jednokrotnego wyboru. Wygeneruj dokładnie cztery opcje odpowiedzi (A, B, C, D).\n"
                "Zwróć wynik wyłącznie w formacie JSON o podanej niżej strukturze kluczy (nie dodawaj żadnych innych tekstów poza JSONem):\n"
                "{\n"
                '  "pytanie": "Treść pytania po polsku...",\n'
                '  "A": "opcja A",\n'
                '  "B": "opcja B",\n'
                '  "C": "opcja C",\n'
                '  "D": "opcja D",\n'
                '  "poprawna": "A lub B lub C lub D",\n'
                '  "wyjasnienie": "Krótkie jednozdaniowe uzasadnienie dlaczego ta odpowiedź jest prawidłowa na podstawie tekstu"\n'
                "}\n\n"
                f"Tekst źródłowy:\n{context_text}"
            )

            loop = asyncio.get_running_loop()
            ai_response = await loop.run_in_executor(
                None, lambda: quiz_llm.invoke(quiz_prompt)
            )
            quiz_data = json.loads(ai_response.content)

            question_text = quiz_data["pytanie"]
            correct_ans = quiz_data["poprawna"].upper().strip()
            rationale_text = quiz_data["wyjasnienie"]

            embed = discord.Embed(
                title="🏆 AKADEMIA ALBIONA — TEST WIEDZY",
                description=f"**{question_text}**",
                color=ALBION_GOLD,
            )
            embed.add_field(name="🇦", value=quiz_data["A"], inline=False)
            embed.add_field(name="🇧", value=quiz_data["B"], inline=False)
            embed.add_field(name="🇨", value=quiz_data["C"], inline=False)
            embed.add_field(name="🇩", value=quiz_data["D"], inline=False)
            embed.set_footer(text="⏱️ Masz 30 sekund na kliknięcie przycisku poniżej!")

            view = QuizView(correct_letter=correct_ans, rationale=rationale_text)
            await ctx.send(embed=embed, view=view)

        except Exception as e:
            print(f"❌ Błąd generowania quizu: {e}")
            await ctx.send(
                "❌ Nie udało mi się w tej chwili ułożyć pytania. Spróbuj ponownie!"
            )


@bot.command(name="reload")
@commands.is_owner()
async def reload_knowledge(ctx):
    """Dynamiczne przeładowanie bazy"""
    global rag_chain
    await ctx.send("🔄 Przeładowywanie...")
    async with ctx.typing():
        try:
            loop = asyncio.get_running_loop()
            new_chain = await loop.run_in_executor(
                None, lambda: build_or_load_rag(force_reload=True)
            )
            if new_chain:
                rag_chain = new_chain
                user_chat_histories.clear()
                embed = discord.Embed(
                    title="✅ Baza RAG odświeżona!",
                    description="Baza wiedzy i lista pytań quizowych zostały zaktualizowane w locie!",
                    color=0x2ECC71,
                )
                await ctx.reply(embed=embed)
            else:
                await ctx.send("❌ Błąd przeładowania.")
        except Exception as e:
            await ctx.send(f"❌ Błąd: {e}")


@reload_knowledge.error
async def reload_knowledge_error(ctx, error):
    """Obsługa błędu, jeśli ktoś inny niż właściciel spróbuje użyć !reload"""
    if isinstance(error, commands.NotOwner):
        embed = discord.Embed(
            title="⛔ Brak uprawnień",
            description="Tylko właściciel bota może odświeżać bazę wiedzy.",
            color=ALBION_RED,
        )
        await ctx.reply(embed=embed)


@bot.command(name="clear")
async def clear_history(ctx):
    """Czyści pamięć rozmowy użytkownika z botem"""
    user_id = ctx.author.id
    if user_id in user_chat_histories:
        user_chat_histories[user_id] = []
        embed = discord.Embed(
            description="🧹 Twoja historia rozmowy ze mną została wyczyszczona!",
            color=ALBION_BLUE,
        )
        await ctx.reply(embed=embed)
    else:
        embed = discord.Embed(
            description="❌ Twój licznik pamięci był już pusty.",
            color=ALBION_BLUE,
        )
        await ctx.reply(embed=embed)


if __name__ == "__main__":
    if not DISCORD_TOKEN:
        print("❌ Brak DISCORD_TOKEN!")
    else:
        bot.run(DISCORD_TOKEN)
