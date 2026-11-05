# AUTO-DOCUMENTATION: logical comments: examples/34-fine-tuning/simple.py
# Purpose: Core fine-tuning mechanism without any ML framework: a tiny 2-layer
#          network is trained with real backpropagation (manual gradients) on a
#          toy task, showing how task loss updates the weights of a pretrained
#          starting point.
# Execution guide: forward/backward helpers first, then the Trainer, then main().

import math
import random


# Purpose: He initialisation is only used when no pretrained weights exist.
def _uniform_weights(fan_in: int, fan_out: int) -> list:
    bound = math.sqrt(6.0 / (fan_in + fan_out))
    return [[random.uniform(-bound, bound) for _ in range(fan_out)] for _ in range(fan_in)]


# Purpose: Sigmoid keeps outputs in (0,1) and has a clean analytic derivative.
def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


# Purpose: A pretrained-style 2-layer MLP storing plain Python matrices.
class TinyNet:
    def __init__(self, pretrained: bool = True):
        self.W1 = _uniform_weights(2, 4)
        self.b1 = [0.0] * 4
        self.W2 = _uniform_weights(4, 1)
        self.b2 = [0.0]
        if pretrained:
            self.W1 = [[0.5, -0.4, 0.3, -0.2], [0.3, 0.5, -0.2, 0.4]]
            self.b1 = [0.1] * 4
            self.W2 = [[0.6], [-0.5], [0.4], [-0.3]]
            self.b2 = [0.0]

    def forward(self, x: list) -> tuple:
        h = [_sigmoid(sum(x[i] * self.W1[i][j] for i in range(2)) + self.b1[j])
             for j in range(4)]
        y = _sigmoid(sum(h[j] * self.W2[j][0] for j in range(4)) + self.b2[0])
        return h, y


# Purpose: Gradient-descent trainer — computes the task-loss gradient and
#          nudges every parameter. This is "fine tuning" at its smallest scale.
class GradientTrainer:
    def __init__(self, net: TinyNet, lr: float = 0.5):
        self.net = net
        self.lr = lr

    # Purpose: Train on labeled pairs; the toy task is logical AND.
    def train(self, data: list, epochs: int = 300) -> list:
        history = []
        for epoch in range(epochs):
            total_loss = 0.0
            for x, label in data:
                total_loss += self._update(x, label)
            if epoch % 50 == 0:
                history.append(round(total_loss, 4))
        return history

    def _update(self, x: list, label: float) -> float:
        net = self.net
        h, y = net.forward(x)
        # MSE loss, then its gradient propagated back through the network.
        loss = 0.5 * (y - label) ** 2
        dy = (y - label) * y * (1 - y)  # dLoss/dy * sigmoid'(net2)

        dW2 = [[h[j] * dy for _ in range(1)] for j in range(4)]
        db2 = [dy]
        dh = [net.W2[j][0] * dy for j in range(4)]
        dnet1 = [dh[j] * h[j] * (1 - h[j]) for j in range(4)]
        dW1 = [[x[i] * dnet1[j] for j in range(4)] for i in range(2)]
        db1 = dnet1

        for j in range(4):
            net.W2[j][0] -= self.lr * dW2[j][0]
            net.b1[j] -= self.lr * db1[j]
        net.b2[0] -= self.lr * db2[0]
        for i in range(2):
            for j in range(4):
                net.W1[i][j] -= self.lr * dW1[i][j]
        return loss


# Purpose: Entry point — train the pretrained net on AND, then verify outputs.
def main() -> None:
    data = [([0.0, 0.0], 0.0), ([0.0, 1.0], 0.0),
            ([1.0, 0.0], 0.0), ([1.0, 1.0], 1.0)]
    net = TinyNet(pretrained=True)
    trainer = GradientTrainer(net, lr=0.5)
    history = trainer.train(data, epochs=300)
    print("loss_history:", history)
    print("predictions:", [round(net.forward(x)[1], 3) for x, _ in data])
    print("final_mse:", round(sum((net.forward(x)[1] - label) ** 2 for x, label in data) / 4, 4))


if __name__ == "__main__":
    main()
