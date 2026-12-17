import ReactMarkdown from "react-markdown";
import { Download } from "lucide-react";

import GlassCard from "../ui/GlassCard";
import { getReportPdf } from "../../services/api";
import { useAuth } from "../../context/authContext";
import { useState } from "react";
import { toast } from "sonner";

function ReportCard({ report, reportId }) {
    const { status } = useAuth();
    const [exporting, setExporting] = useState(false);

    const exportPDF = async () => {

        if (
            status !== "authenticated" ||
            !reportId ||
            exporting
        ) return;

        setExporting(true);

        try {

            const response = await getReportPdf(reportId);

            const url = window.URL.createObjectURL(response.data);

            const link = document.createElement("a");

            link.href = url;
            link.download = "ASCENT_Investment_Report.pdf";

            document.body.appendChild(link);

            link.click();

            link.remove();

            setTimeout(() => {
                window.URL.revokeObjectURL(url);
            }, 1000);

        } catch {

            toast.error("Unable to export PDF. Please try again.");

        } finally {

            setExporting(false);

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


                {report && reportId && status === "authenticated" && (

                    <button
                        onClick={exportPDF}
                        disabled={exporting}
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
                            disabled:opacity-50
                            disabled:cursor-not-allowed
                        "
                    >

                        <Download size={16} />
                        {exporting ? "Exporting..." : "Export PDF"}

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