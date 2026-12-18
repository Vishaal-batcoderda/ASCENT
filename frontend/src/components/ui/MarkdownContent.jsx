import ReactMarkdown from "react-markdown";

function MarkdownContent({ children, className = "" }) {
    return (
        <article className={`ascent-markdown ${className}`.trim()}>
            <ReactMarkdown>{children}</ReactMarkdown>
        </article>
    );
}

export default MarkdownContent;
