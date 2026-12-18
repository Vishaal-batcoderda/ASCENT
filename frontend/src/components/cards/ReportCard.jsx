import { Download } from "lucide-react";

import GlassCard from "../ui/GlassCard";
import MarkdownContent from "../ui/MarkdownContent";
import { getReportPdf } from "../../services/api";
import { useAuth } from "../../context/authContext";
import { useState } from "react";
import { toast } from "sonner";
import { hasPartialReportContent } from "../../utils/reportContent";

function ReportCard({ report, reportId, partialReport }) {
    const { status } = useAuth();
    const [exporting, setExporting] = useState(false);
    const hasFinalReport = typeof report === "string" && report.trim().length > 0;
    const hasPartialReport = hasPartialReportContent(partialReport);

    if (!hasFinalReport && !hasPartialReport) return null;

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
                        {hasFinalReport ? "VERDICT" : "RESEARCH"}
                    </p>

                    <h2 className="card-title mt-2">
                        {hasFinalReport ? "Investment Report" : "Research saved"}
                    </h2>

                </div>


                {reportId && status === "authenticated" && (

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


            {hasFinalReport ? (
                <MarkdownContent>
                    {report}
                </MarkdownContent>
            ) : (
                <p className="card-description">
                    This saved research has no consolidated narrative. Export the available research details as a PDF.
                </p>
            )}

        </GlassCard>

    );
}

export default ReportCard;