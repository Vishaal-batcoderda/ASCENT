import { motion } from "framer-motion";

function GlassCard({ children, className = "" }) {
    return (
        <motion.div
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{
                duration: 0.25,
                ease: "easeOut",
            }}
            whileHover={{
                y: -2,
                transition: {
                    duration: 0.12,
                    ease: "easeOut",
                },
            }}
            className={`
                rounded-3xl
                border
                p-7

                bg-[var(--card)]
                border-[var(--border)]

                shadow-none

                transition-all
                duration-150

                hover:border-[var(--judgment)]

                ${className}
            `}
        >
            {children}
        </motion.div>
    );
}

export default GlassCard;