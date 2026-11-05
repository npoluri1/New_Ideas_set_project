package com.example.advanced;

// AUTO-DOCUMENTATION: logical comments: examples/20-spring-ai/advanced/src/main/java/com/example/advanced/SubmitOrderTool.java
// Purpose: Bank-grade tool with a human-in-the-loop approval gate: the model
//          may submit an order, list pending approvals, and approve one — but
//          the venue is only ever "filled" after an operator approves.
// Important: This is Spring AI tool calling constraining high-impact actions;
//            MAS model-risk guidance requires exactly this kind of HITL gate.
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

import org.springframework.ai.tool.annotation.Tool;
import org.springframework.ai.tool.annotation.ToolParam;
import org.springframework.stereotype.Component;

@Component
public class SubmitOrderTool {

    // Purpose: Minimal in-memory approval ledger.
    // Important: Demo store; production persists to the audit DB so operator
    //            decisions survive restarts and satisfy IM8 retention.
    private static final class ApprovalService {
        private final List<PendingApproval> pending = new ArrayList<>();

        PendingApproval request(String symbol, String side, int quantity) {
            PendingApproval p = new PendingApproval(
                    "ORD-" + UUID.randomUUID().toString().substring(0, 8), symbol, side, quantity);
            pending.add(p);
            return p;
        }

        List<PendingApproval> all() {
            return new ArrayList<>(pending);
        }

        boolean approve(String orderId) {
            return pending.removeIf(p -> p.orderId().equals(orderId));
        }
    }

    private final ApprovalService approvals = new ApprovalService();

    // Purpose: Immutable value type returned by tool calls.
    public record SubmitResult(String orderId, String status, String note) {}

    public record PendingApproval(String orderId, String symbol, String side, int quantity) {}

    @Tool(description = "Submit a buy/sell order. Returns APPROVAL_PENDING; an operator must approve it before execution.")
    public SubmitResult submit(
            @ToolParam(description = "Ticker symbol, e.g. AAPL") String symbol,
            @ToolParam(description = "BUY or SELL") String side,
            @ToolParam(description = "Positive quantity") int quantity) {
        PendingApproval p = approvals.request(symbol, side, quantity);
        return new SubmitResult(p.orderId(), "APPROVAL_PENDING", "Awaiting human operator approval");
    }

    @Tool(description = "List orders currently awaiting operator approval.")
    public List<PendingApproval> listPendingApprovals() {
        return approvals.all();
    }

    @Tool(description = "Approve a pending order by its order id; only then is the order executed.")
    public SubmitResult approve(@ToolParam(description = "Order id from submit") String orderId) {
        if (!approvals.approve(orderId)) {
            return new SubmitResult(orderId, "NOT_FOUND", "No such pending order");
        }
        return new SubmitResult(orderId, "FILLED", "Executed after HITL approval");
    }
}
