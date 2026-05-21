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
    print(f"✅ Logged in as bot: {bot.user.name}")
    rag_chain = build_or_load_rag()
    print("⚔️ System ready! Time for commands.")


@bot.command(name="ask")
async def ask_rag(ctx, *, question: str):
    """Command !ask (Question to the RAG knowledge base)"""
    if not rag_chain:
        await ctx.send("❌ RAG knowledge base is not loaded.")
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

            answer = response.get("answer", "No answer found.")
            sources = response.get("context", [])

            chat_history.append(HumanMessage(content=question))
            chat_history.append(AIMessage(content=answer))
            if len(chat_history) > MAX_HISTORY_LEN:
                user_chat_histories[user_id] = chat_history[-MAX_HISTORY_LEN:]

            source_names = set(
                os.path.basename(doc.metadata["source"]) for doc in sources
            )

            embed = discord.Embed(
                title="📚 Answer from the RAG database",
                color=ALBION_BLUE,
                description=answer,
            )
            embed.add_field(
                name="📖 Sources:",
                value=f"{', '.join(source_names) if source_names else 'None'}",
                inline=False,
            )
            embed.set_footer(
                text=f"Question from: {ctx.author.display_name}",
                icon_url=ctx.author.display_avatar.url,
            )

            await ctx.reply(embed=embed)
        except Exception as e:
            await ctx.send(f"❌ Error: {e}")


@bot.command(name="quiz")
async def launch_quiz(ctx):
    """Generates a unique quiz question based on a random file from the knowledge base"""
    chunks = get_all_docs_chunks()
    if not chunks:
        await ctx.send("❌ The knowledge base is empty. I don't have anything to create a quiz from!")
        return

    await ctx.send(
        "🎲 The AI engineer is preparing a difficult Albion knowledge question... Please wait..."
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
                "You are a quiz creator for the game Albion Online. Based on the following source text, create a single "
                "interesting and unique multiple-choice test question. Generate exactly four answer options (A, B, C, D).\n"
                "Return the result exclusively in JSON format with the following key structure (do not add any other text outside the JSON):\n"
                "{\n"
                '  "question": "Question content in user language...",\n'
                '  "A": "option A",\n'
                '  "B": "option B",\n'
                '  "C": "option C",\n'
                '  "D": "option D",\n'
                '  "correct": "A or B or C or D",\n'
                '  "explanation": "Brief one-sentence explanation of why this answer is correct based on the text"\n'
                "}\n\n"
                f"Source text:\n{context_text}"
            )

            loop = asyncio.get_running_loop()
            ai_response = await loop.run_in_executor(
                None, lambda: quiz_llm.invoke(quiz_prompt)
            )
            quiz_data = json.loads(ai_response.content)

            question_text = quiz_data["question"]
            correct_ans = quiz_data["correct"].upper().strip()
            rationale_text = quiz_data["explanation"]

            embed = discord.Embed(
                title="🏆 ALBION ACADEMY — KNOWLEDGE TEST",
                description=f"**{question_text}**",
                color=ALBION_GOLD,
            )
            embed.add_field(name="🇦", value=quiz_data["A"], inline=False)
            embed.add_field(name="🇧", value=quiz_data["B"], inline=False)
            embed.add_field(name="🇨", value=quiz_data["C"], inline=False)
            embed.add_field(name="🇩", value=quiz_data["D"], inline=False)
            embed.set_footer(text="⏱️ You have 30 seconds to click the button below!")

            view = QuizView(correct_letter=correct_ans, rationale=rationale_text)
            await ctx.send(embed=embed, view=view)

        except Exception as e:
            print(f"❌ Error generating quiz: {e}")
            await ctx.send(
                "❌ I couldn't create a question at the moment. Please try again!"
            )


@bot.command(name="reload")
@commands.is_owner()
async def reload_knowledge(ctx):
    """Dinamically reloads the RAG knowledge base and quiz questions without restarting the bot"""
    global rag_chain
    await ctx.send("🔄 Reloading...")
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
                    title="✅ RAG knowledge base reloaded!",
                    description="The knowledge base and quiz question list have been updated in real-time!",
                    color=0x2ECC71,
                )
                await ctx.reply(embed=embed)
            else:
                await ctx.send("❌ Error occurred while reloading.")
        except Exception as e:
            await ctx.send(f"❌ Error: {e}")


@reload_knowledge.error
async def reload_knowledge_error(ctx, error):
    """Handle error if someone other than the owner tries to use !reload"""
    if isinstance(error, commands.NotOwner):
        embed = discord.Embed(
            title="⛔ No permissions",
            description="Only the bot owner can refresh the knowledge base.",
            color=ALBION_RED,
        )
        await ctx.reply(embed=embed)


@bot.command(name="clear")
async def clear_history(ctx):
    """Clears the user's chat history with the RAG system, allowing for a fresh start in conversations and quizzes."""
    user_id = ctx.author.id
    if user_id in user_chat_histories:
        user_chat_histories[user_id] = []
        embed = discord.Embed(
            description="🧹 Your chat history with me has been cleared!",
            color=ALBION_BLUE,
        )
        await ctx.reply(embed=embed)
    else:
        embed = discord.Embed(
            description="❌ Your memory counter was already empty.",
            color=ALBION_BLUE,
        )
        await ctx.reply(embed=embed)


if __name__ == "__main__":
    if not DISCORD_TOKEN:
        print("❌ DISCORD_TOKEN is not set in the environment variables. Please add it to the .env file.")
    else:
        bot.run(DISCORD_TOKEN)
