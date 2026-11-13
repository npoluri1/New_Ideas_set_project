package com.aios.billing.model;

import jakarta.persistence.*;
import lombok.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.UUID;

@Entity
@Table(name = "usage_metering")
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class UsageMeter {
    @Id @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;
    private String tenantId;
    private String agentType;
    private String metricType;
    private Long quantity;
    private BigDecimal cost;
    private LocalDateTime recordedAt;
    @PrePersist
    protected void onCreate() { recordedAt = LocalDateTime.now(); }
}
