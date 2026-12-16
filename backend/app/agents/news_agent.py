from app.services.news_service import news_service
from app.services.llm_service import llm_service
from app.prompts.news_prompt import NEWS_SYSTEM_PROMPT


class NewsAgent:

    def summarize_news(self, ticker: str):

        articles = news_service.get_news(ticker)

        # No articles = no LLM call.
        if not articles:
            return (
                f"No recent news articles were available "
                f"for {ticker} from the current data source. "
                "News sentiment cannot be determined."
            )

        prompt = f"Recent news retrieved for {ticker}:\n\n"

        for index, article in enumerate(articles, start=1):

            prompt += (
                f"{index}.\n"
                f"Title: {article['title']}\n"
                f"Summary: {article['summary']}\n"
                f"Publisher: {article.get('publisher') or 'Unknown'}\n"
                f"Published: {article.get('published') or 'Unknown'}\n"
                f"Source URL: {article.get('url') or 'Unavailable'}\n\n"
            )

        prompt += f"""
You are analyzing news relevant to the stock: {ticker}.

The retrieved articles may include company, competitor,
supplier, customer, or broader market news.

Instructions:
1. Include only news with a clear connection to {ticker}.
2. Explain why each included article matters to the company.
3. Ignore unrelated articles.
4. Base all claims on the supplied article information.
5. Do not invent facts, events, dates, or sources.
6. Provide overall sentiment as Bullish, Neutral, or Bearish
   only when sufficient relevant evidence exists.
7. Otherwise state that sentiment cannot be determined.
8. Keep the analysis under 120 words.
"""

        return llm_service.chat(
            prompt,
            NEWS_SYSTEM_PROMPT,
            max_tokens=1800,
            reasoning_effort="low",
        )


news_agent = NewsAgent()