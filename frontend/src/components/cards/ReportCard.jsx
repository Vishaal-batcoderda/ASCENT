import ReactMarkdown from "react-markdown";
import { Download } from "lucide-react";

import GlassCard from "../ui/GlassCard";
import api from "../../services/api";

function ReportCard({ report, reportId }) {

    const exportPDF = async () => {

        try {

            const response = await api.get(
                `/reports/${reportId}/pdf`,
                {
                    responseType: "blob",
                }
            );

            const url = window.URL.createObjectURL(
                new Blob(
                    [response.data],
                    {
                        type: "application/pdf",
                    }
                )
            );

            const link = document.createElement("a");

            link.href = url;
            link.download = "ASCENT_Investment_Report.pdf";

            document.body.appendChild(link);

            link.click();

            link.remove();

            window.URL.revokeObjectURL(url);

        } catch (error) {

            console.error(
                "Failed to export PDF:",
                error
            );

        }

    };


    return (

        <GlassCard>

            <div className="mb-7 flex items-start justify-between gap-6">

                <div>

                    <p className="section-label">
                        VERDICT
                    </p>

                    <h2 className="card-title mt-2">
                        Investment Report
                    </h2>

                </div>


                {report && reportId && (

                    <button
                        onClick={exportPDF}
                        className="
                            flex
                            items-center
                            gap-2
                            rounded-lg
                            border
                            border-[var(--border)]
                            bg-[var(--surface)]
                            px-4
                            py-2
                            text-sm
                            text-[var(--text-secondary)]
                            transition-colors
                            hover:bg-[var(--card)]
                            hover:text-[var(--text-primary)]
                        "
                    >

                        <Download size={16} />

                        Export PDF

                    </button>

                )}

            </div>


            {report ? (

                <article
                    className="
                        max-w-none
                        leading-8
                        text-[var(--text-primary)]
                    "
                >

                    <ReactMarkdown>
                        {report}
                    </ReactMarkdown>

                </article>

            ) : (

                <p className="card-description">
                    Analyze a stock to generate an AI report.
                </p>

            )}

        </GlassCard>

    );
}

export default ReportCard;