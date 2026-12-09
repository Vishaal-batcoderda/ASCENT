import yfinance as yf
import logging

logger = logging.getLogger(__name__)

class NewsService:

    def get_news(self, ticker: str, limit: int = 5):

        if limit <= 0:
            return []

        try:
            stock = yf.Ticker(ticker)
            news = stock.get_news(count=limit, tab="news") or []

        except Exception:
            logger.exception("News retrieval unavailable for %s", ticker)
            return []

        articles = []

        for article in news:

            if len(articles) >= limit:
                break

            if not isinstance(article, dict):
                continue

            # Support both nested and legacy formats.
            content = article.get("content") or article

            if not isinstance(content, dict):
                continue

            provider = content.get("provider") or {}
            canonical_url = content.get("canonicalUrl") or {}

            title = content.get("title") or ""
            summary = content.get("summary") or ""

            # Ignore unusable articles.
            if not title.strip() and not summary.strip():
                continue

            publisher = (
                provider.get("displayName")
                if isinstance(provider, dict)
                else None
            ) or content.get("publisher")

            url = (
                canonical_url.get("url")
                if isinstance(canonical_url, dict)
                else None
            ) or content.get("link")

            published = (
                content.get("pubDate")
                or content.get("providerPublishTime")
            )

            articles.append({
                "title": title,
                "summary": summary,
                "publisher": publisher,
                "published": published,
                "url": url,
            })

        return articles


news_service = NewsService()