# Glossary

Terms used substantively in two or more designs, in alphabetical order. A term only one design uses is explained in that design, where it first appears. Each entry defines the concept and stops: no resource names, defaults, owners or roadmap timing ([How We Design, Terms and the glossary](./how-we-design.md#terms-and-the-glossary)).

| Term | Definition |
|---|---|
| Capability | One thing the infrastructure provides, such as the network, remote access to hosts or backups. Each capability is designed in its own D1 and D2 |
| Environment | One separate deployment of the infrastructure, such as staging or production |
| Layer | A part of an environment that is planned and applied on its own, with its own state. A later layer reads an earlier layer's outputs |
| Pipeline | The automation that applies merged changes to real environments. Nothing else changes a real environment |
