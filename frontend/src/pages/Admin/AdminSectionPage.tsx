import { ShieldCheck } from "lucide-react";
import { Card } from "../../components/common/Card";
import { EmptyState } from "../../components/common/EmptyState";
import { PageHeader } from "../../components/common/PageHeader";
import { StatusBadge } from "../../components/common/StatusBadge";

interface AdminSectionPageProps {
  title: string;
  subtitle: string;
  prdLabel?: string;
}

export function AdminSectionPage({
  title,
  subtitle,
  prdLabel = "PRD 17 WORKFLOW",
}: AdminSectionPageProps) {
  return (
    <div className="space-y-6">
      <PageHeader
        title={title}
        subtitle={subtitle}
        badge={<StatusBadge label={prdLabel} variant="gold" />}
      />

      <Card
        title={`${title} Queue`}
        subtitle="Administrative workflow foundation"
        actions={<StatusBadge label="Awaiting PRD 17" variant="warning" />}
      >
        <EmptyState
          icon={<ShieldCheck className="h-5 w-5 text-gold" />}
          title={`${title} foundation ready`}
          description="Operational queues, RBAC-audited actions, and moderation controls for this module will be enabled in PRD 17."
        />
      </Card>
    </div>
  );
}
