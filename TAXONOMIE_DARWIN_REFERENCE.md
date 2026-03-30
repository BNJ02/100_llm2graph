# Taxonomie Darwin SCADA -- Reference complete

Ce fichier contient TOUS les elements de la taxonomie pour permettre
de generer des paires (question, Cypher) avec les vrais noms.

## 1. Entity Types (types d'equipements) -- 170

| EntityType | Nb mesures | Exemples de mesures |
|---|---|---|
| ARRAY_BOX | 1089 | DcCurrent, DcPower, DcVoltage, DcCurrent2... |
| AUXILIARY | 3 | AuxCommissioningCumulatedActiveEnergy, HVACActivated, AuxActivePower |
| AUX_MEDIUM_VOLTAGE_FEEDER | 19 | AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN... |
| AUX_MV_CIRCUIT_BREAKER | 2 | CircuitBreakerClosed, CircuitBreakerOpened |
| AUX_MV_DOUBLE_TRANSFORMER | 1 | MvWindingTemperatureAlarm |
| AUX_MV_SWITCHING_DEVICE_DISCONNECTOR | 2 | DisconnectorClosed, DisconnectorOpened |
| AUX_MV_SWITCHING_DEVICE_FUSE | 1 | BlowFuse |
| AUX_MV_SWITCHING_DEVICE_GROUND | 2 | EarthingSwitchClosed, EarthingSwitchOpened |
| AUX_MV_SWITCHING_DEVICE_SWITCH | 2 | SwitchClosed, SwitchOpened |
| BATTERY_BANK | 11 | DcCurrent, BatteryChargeLevel, NumberOfRacksConnected, DcPower... |
| CAP_MEDIUM_VOLTAGE_FEEDER | 19 | AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN... |
| CAP_MV_CAPACITOR_BANK | 5 | CapacitorBankControlReset, CapacitorBankControlAutoModeActivated, CapacitorBankControlManualModeActivated, CapacitorBankControlStarted... |
| CAP_MV_CIRCUIT_BREAKER | 2 | CircuitBreakerClosed, CircuitBreakerOpened |
| CAP_MV_SWITCHING_DEVICE_DISCONNECTOR | 2 | DisconnectorClosed, DisconnectorOpened |
| CAP_MV_SWITCHING_DEVICE_FUSE | 1 | BlowFuse |
| CAP_MV_SWITCHING_DEVICE_GROUND | 2 | EarthingSwitchClosed, EarthingSwitchOpened |
| CAP_MV_SWITCHING_DEVICE_SWITCH | 2 | SwitchClosed, SwitchOpened |
| CONTROL_MODE | 2 | LocalControlMode, SpecialOperatingModeOn |
| DAM | 2 | WaterLevel, WaterLevel2 |
| DAM_RESERVOIR | 5 | WaterLevel, MaximumHeight, MinimumHeight, SpillwayWaterflow... |
| ELECTRICAL_SUBSTATION | 8 | LvRoomSurgeArrester, RebootBoxEthernet, RebootVpn, SurgeArrester... |
| ELEC_SUBSTATION_DOOR | 3 | LvRoomIntrusion, MvRoomIntrusion, RoomTransformerIntrusion |
| ELEC_SUBSTATION_ELECTRICAL_METER | 18 | AcCurrentI1, AcCurrentI2, AcCurrentI3, ConsumedActiveEnergy10Minutes... |
| EMERGENCY_STOP | 3 | LvRoomEmergencyStop, MvRoomEmergencyStop, ExternalLvRoomEmergencyStop |
| ETH_MEDIUM_VOLTAGE_FEEDER | 13 | AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN... |
| ETH_MV_CIRCUIT_BREAKER | 2 | CircuitBreakerClosed, CircuitBreakerOpened |
| ETH_MV_SWITCHING_DEVICE_DISCONNECTOR | 2 | DisconnectorClosed, DisconnectorOpened |
| ETH_MV_SWITCHING_DEVICE_FUSE | 1 | BlowFuse |
| ETH_MV_SWITCHING_DEVICE_GROUND | 2 | EarthingSwitchClosed, EarthingSwitchOpened |
| FD_MEDIUM_VOLTAGE_FEEDER | 19 | AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN... |
| FD_MV_CIRCUIT_BREAKER | 3 | CircuitBreakerClosed, CircuitBreakerOpened, DisconnectorOpened |
| FD_MV_SWITCHING_DEVICE_DISCONNECTOR | 3 | DisconnectorClosed, DisconnectorOpened, LocalControlActivated |
| FD_MV_SWITCHING_DEVICE_FUSE | 1 | BlowFuse |
| FD_MV_SWITCHING_DEVICE_GROUND | 2 | EarthingSwitchClosed, EarthingSwitchOpened |
| FD_MV_SWITCHING_DEVICE_SWITCH | 4 | SwitchClosed, SwitchOpened, LocalControlActivated, Pas de tag DARWIN |
| FEEDER | 19 | ReactivePower, ActivePower, CircuitBreakerClosed, CircuitBreakerOpened... |
| FIRE_PROTECTION_ROOM | 3 | LvRoomFireAlarm, MvRoomFireAlarm, TransformerRoomFireAlarm |
| FLTI_MEDIUM_VOLTAGE_FEEDER | 13 | AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN... |
| FLTI_MV_CIRCUIT_BREAKER | 2 | CircuitBreakerClosed, CircuitBreakerOpened |
| FLTI_MV_SWITCHING_DEVICE_DISCONNECTOR | 2 | DisconnectorClosed, DisconnectorOpened |
| FLTI_MV_SWITCHING_DEVICE_FUSE | 1 | BlowFuse |
| FLTI_MV_SWITCHING_DEVICE_GROUND | 2 | EarthingSwitchClosed, EarthingSwitchOpened |
| FLTI_MV_SWITCHING_DEVICE_SWITCH | 2 | SwitchClosed, SwitchOpened |
| FLTO_MEDIUM_VOLTAGE_FEEDER | 13 | AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN... |
| FLTO_MV_CIRCUIT_BREAKER | 2 | CircuitBreakerClosed, CircuitBreakerOpened |
| FLTO_MV_SWITCHING_DEVICE_DISCONNECTOR | 2 | DisconnectorClosed, DisconnectorOpened |
| FLTO_MV_SWITCHING_DEVICE_FUSE | 1 | BlowFuse |
| FLTO_MV_SWITCHING_DEVICE_GROUND | 2 | EarthingSwitchClosed, EarthingSwitchOpened |
| FLTO_MV_SWITCHING_DEVICE_SWITCH | 2 | SwitchClosed, SwitchOpened |
| FOREBAY | 10 | AverageWaterflow24h, FillingDuration, MaximumAvailableWaterflow, RemainingTimeBeforeProgram... |
| GENERATOR | 25 | VibrationsPositionAxialUpperBearingSupport, VibrationsPositionRadialLowerBearingSupport, VibrationsPositionRadialUpperBearingSupport, VibrationsSpeedRadialGeneratorBearing... |
| GRID_MEDIUM_VOLTAGE_FEEDER | 14 | AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN... |
| GRID_MV_CIRCUIT_BREAKER | 2 | CircuitBreakerClosed, CircuitBreakerOpened |
| GRID_MV_SWITCHING_DEVICE_DISCONNECTOR | 2 | DisconnectorClosed, DisconnectorOpened |
| GRID_MV_SWITCHING_DEVICE_FUSE | 1 | BlowFuse |
| GRID_MV_SWITCHING_DEVICE_GROUND | 2 | EarthingSwitchClosed, EarthingSwitchOpened |
| GRID_MV_SWITCHING_DEVICE_SWITCH | 2 | SwitchClosed, SwitchOpened |
| GRID_STATION | 165 | AcCurrentI1, AcCurrentI2, AcCurrentI3, MeanCurrent... |
| GROUP | 1 | ActivePower |
| GTE_PROTECTION | 2 | MainCbProtectionRelayGteTooLong, MainCbProtectionRelayGteTrip |
| HYDRAULIC_GROUP | 7 | MarginCapacityActivePower, PowerPurchaseAgreementActivePower, ActivePower, TotalLakeVolume... |
| HYDRAULIC_POWER_UNIT | 1 | OilTemperatureGuideVanes |
| INTERMEDIATE_WATER_INTAKE | 2 | WaterLevel, Waterflow |
| INVERTER | 288 | ContingencyFault, DefaultCode, Fault, InverterAl1... |
| INVERTER_BESS | 13 | AcCurrentRMS, DcCurrent, CumulativeEnergyConsumed, PowerFactor... |
| INVERTER_BESS_PV | 46 | AcCurrentAvg, AcCurrentI1, AcCurrentI2, AcCurrentI3... |
| ITS | 225 | Aux24vFaultSynthesis, Aux48vFaultSynthesis, AuxAlarm, AuxFaultSynthesis... |
| ITS_BESS | 6 | DoorOpen, OperationMode, Temperature, AcVoltageV1... |
| ITS_BESS_PV | 36 | AcCurrentAvg, AcCurrentI1, AcCurrentI2, AcCurrentI3... |
| ITS_DOOR | 6 | LvRoomIntrusion, MvRoomIntrusion, TransformerRoomIntrusion, TransformerOverTemperatureAlarm... |
| ITS_SWITCHGEAR | 27 | CircuitBreakerOpened, AuxMainCbCircuitBreakerOpened, SwitchDisconnectorLocalMode, SwitchDisconnectorOpened... |
| ITS_SWITCHGEAR_LINE | 7 | CircuitBreakerOpened, SwitchDisconnectorClosed, CircuitBreakerOpeningCmd, CircuitBreakerClosingCmd... |
| ITS_TRANSFORMER | 2 | TransformerGasPressureTemperatureAlarm, TransformerOverTemperatureAlarm |
| LAKE | 2 | DownstreamWaterflow, Volume |
| LINE_EHV_CIRCUIT_BREAKER | 2 | CircuitBreakerClosed, CircuitBreakerOpened |
| LINE_EHV_SWITCHING_DEVICE_DISCONNECTOR | 2 | DisconnectorClosed, DisconnectorOpened |
| LINE_EHV_SWITCHING_DEVICE_FUSE | 1 | BlowFuse |
| LINE_EHV_SWITCHING_DEVICE_GROUND | 2 | EarthingSwitchClosed, EarthingSwitchOpened |
| LINE_EXTRA_HIGH_VOLTAGE_FEEDER | 14 | AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN... |
| LINE_HIGH_VOLTAGE_FEEDER | 14 | AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN... |
| LINE_HV_CIRCUIT_BREAKER | 2 | CircuitBreakerClosed, CircuitBreakerOpened |
| LINE_HV_SWITCHING_DEVICE_DISCONNECTOR | 2 | DisconnectorClosed, DisconnectorOpened |
| LINE_HV_SWITCHING_DEVICE_FUSE | 1 | BlowFuse |
| LINE_HV_SWITCHING_DEVICE_GROUND | 2 | EarthingSwitchClosed, EarthingSwitchOpened |
| LINK_MEDIUM_VOLTAGE_FEEDER | 14 | AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN... |
| LINK_MV_CIRCUIT_BREAKER | 2 | CircuitBreakerClosed, CircuitBreakerOpened |
| LINK_MV_SWITCHING_DEVICE_DISCONNECTOR | 2 | DisconnectorClosed, DisconnectorOpened |
| LINK_MV_SWITCHING_DEVICE_FUSE | 1 | BlowFuse |
| LINK_MV_SWITCHING_DEVICE_GROUND | 2 | EarthingSwitchClosed, EarthingSwitchOpened |
| LINK_MV_SWITCHING_DEVICE_SWITCH | 2 | SwitchClosed, SwitchOpened |
| LOW_LEVEL_RESERVOIR | 1 | WaterLevel |
| LOW_VOLTAGE | 10 | CircuitBreakerClosed, CircuitBreakerOpened, AcVoltageU12, AcVoltageU1N... |
| MEDIUM_VOLTAGE | 1 | MvVacVoltageAbsence |
| MOTOR | 3 | LowerThrustBearingTemperatureMotor, ThrustBearingShellTemperature, UpperThrustBearingTemperatureMotor |
| MTR_MEDIUM_VOLTAGE_FEEDER | 14 | AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN... |
| MTR_MV_CIRCUIT_BREAKER | 2 | CircuitBreakerClosed, CircuitBreakerOpened |
| MTR_MV_SWITCHING_DEVICE_DISCONNECTOR | 2 | DisconnectorClosed, DisconnectorOpened |
| MTR_MV_SWITCHING_DEVICE_FUSE | 1 | BlowFuse |
| MTR_MV_SWITCHING_DEVICE_GROUND | 2 | EarthingSwitchClosed, EarthingSwitchOpened |
| MTR_MV_SWITCHING_DEVICE_SWITCH | 3 | SwitchClosed, SwitchOpened, DisconnectorOpened |
| NEEDLE_VALVE | 1 | NeedleValvePosition |
| OVERCURRENT_PROTECTION | 1 | InstantOvercurrentTrip |
| OVERPOWER_PROTECTION | 1 | OverPowerTrip |
| PLANT | 15 | InstantaneousPumpingWaterflow, LevelSetpoint, PumpingWaterflow, Waterflow... |
| PLANT_PENSTOCK | 5 | DownstreamWaterflow, PenstockPressure, PenstockWaterflow, UpstreamWaterflow... |
| PLANT_PENSTOCK_BACKFLOW | 1 | PenstockPressure |
| POWERBLOCK | 144 | AcCurrentAvg, AcCurrentI1, AcCurrentI1Pwb1, AcCurrentI1Pwb2... |
| POWERPLANT | 4 | ReactivePower, Waterflow, ActivePower, Frequency |
| PROTECTION | 68 | MainCbProtectionRelayC13_100Trip, MainCbProtectionRelayGteTrip, OverpowerTrip, OverPowerTrip... |
| PRT_MV_CIRCUIT_BREAKER | 5 | CircuitBreakerClosed, CircuitBreakerOpened, SwitchDisconnectorClosed, SwitchDisconnectorOpened... |
| PRT_MV_SWITCHING_DEVICE_DISCONNECTOR | 2 | DisconnectorClosed, DisconnectorOpened |
| PRT_MV_SWITCHING_DEVICE_DOUBLE_DISCONNECTOR | 3 | DoubleDisconnectorClosed, DoubleDisconnectorOpened, DisconnectorOpened |
| PRT_MV_SWITCHING_DEVICE_FUSE | 1 | BlowFuse |
| PRT_MV_SWITCHING_DEVICE_GROUND | 2 | EarthingSwitchClosed, EarthingSwitchOpened |
| PRT_MV_SWITCHING_DEVICE_SWITCH | 2 | SwitchClosed, SwitchOpened |
| PUMPING_GALERY | 2 | PumpingGalleryWaterLevel, PumpingWaterLevel |
| PYRANOMETER | 16 | DiffuseHorizontalIrradiance, DirectNormalIrradiance, HorizontalIrradiance, IrradianceExclusionActivated... |
| RACK | 10 | DcCurrent, Humidity, InsulationResistance, DcPower... |
| REMOTE_TERMINAL_UNIT | 44 | GridRtuConnectAuthorizationOn, GridRtuConnectWaitingAuthorizationOn, GridRtuConnectionAuthorizationGridRequest, GridRtuFarmConnectedToGrid... |
| SOLARFARM | 29 | TiltedIrradiance, HorizontalIrradiance, CosPhi, InternalNbOK... |
| SPEED_LOAD_GOVERNOR | 6 | DerivationTime, DroopSpeedControl, IntegrationTime, LimitPosition... |
| SPR_MEDIUM_VOLTAGE_FEEDER | 13 | AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN... |
| SPR_MV_CIRCUIT_BREAKER | 2 | CircuitBreakerClosed, CircuitBreakerOpened |
| SPR_MV_SWITCHING_DEVICE_DISCONNECTOR | 2 | DisconnectorClosed, DisconnectorOpened |
| SPR_MV_SWITCHING_DEVICE_FUSE | 1 | BlowFuse |
| SPR_MV_SWITCHING_DEVICE_GROUND | 2 | EarthingSwitchClosed, EarthingSwitchOpened |
| STRING | 11 | DcCurrent, DcPower, DcVoltage, DcCurrent1Dep... |
| SUBSIDIARY | 3 | PowerPurchaseAgreementActivePower, ActivePower, MarginCapacityActivePower |
| SUBSTATION | 68 | BatteryChargeLevel, OwnerMeterPowerFactor, MvRoomIntrusion, GridRtu... |
| SUBSTATION_ELECTRICAL_METER | 19 | AcCurrentI1, AcCurrentI2, AcCurrentI3, ConsumedActiveEnergy10Minutes... |
| SUBSTATION_GENERATOR | 3 | CommissioningCumulatedActiveEnergy, DailyCumulatedActiveEnergy, CosPhi |
| SUCTION_HEAD_RACE | 1 | PumpingWaterLevel |
| SURGE_TANK | 6 | SurgeTankPressure, SurgeTankWaterLevel, SurgeTankWaterLevelCorrection, TheoreticalWaterLevel... |
| TAILRACE | 3 | SpillwayWaterLevel, SpillwayWaterflow, WaterLevel |
| TRACKER | 17 | TrackerAngle, TrackerSetpointAngle, CurrentMotor, TrackerMotorCurrent... |
| TRACKER_CONTROLLER | 2 | SnowHeight, WindSpeed |
| TRANSFORMER | 26 | GasPressureTemperatureRelayGasStop, GasPressureTemperatureRelayGasWarning, GasPressureTemperatureRelayTemperatureStop, GasPressureTemperatureRelayTemperatureWarning... |
| TRANSMISSION_LINE | 2 | ActivePower, ReactivePower |
| TRS_EHV_CIRCUIT_BREAKER | 2 | CircuitBreakerClosed, CircuitBreakerOpened |
| TRS_EXTRA_HIGH_VOLTAGE_FEEDER | 14 | AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN... |
| TRS_HIGH_VOLTAGE_FEEDER | 21 | AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN... |
| TRS_HV_CIRCUIT_BREAKER | 2 | CircuitBreakerClosed, CircuitBreakerOpened |
| TRS_HV_SWITCHING_DEVICE_DISCONNECTOR | 2 | DisconnectorClosed, DisconnectorOpened |
| TRS_HV_SWITCHING_DEVICE_FUSE | 1 | BlowFuse |
| TRS_HV_SWITCHING_DEVICE_GROUND | 2 | EarthingSwitchClosed, EarthingSwitchOpened |
| TRS_MEDIUM_VOLTAGE_FEEDER | 21 | AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN... |
| TRS_MV_CIRCUIT_BREAKER | 2 | CircuitBreakerClosed, CircuitBreakerOpened |
| TRS_MV_SWITCHING_DEVICE_DISCONNECTOR | 2 | DisconnectorClosed, DisconnectorOpened |
| TRS_MV_SWITCHING_DEVICE_FUSE | 1 | BlowFuse |
| TRS_MV_SWITCHING_DEVICE_GROUND | 2 | EarthingSwitchClosed, EarthingSwitchOpened |
| TURBINE | 38 | LimitPosition, OpeningSetpoint, ServoMotor1Position, ServoMotor2Position... |
| UNINTERRUPTIBLE_POWER_SUPPLY | 11 | Ups48VdcGeneralAlarm, Alarms.Alm_DefCom, Ups48VdcLowBattery, CircuitBreakerClosed... |
| UNIT | 5 | ActivePower, PumpingWaterflow, Waterflow, ReactivePower... |
| UNIT_GENERATOR | 11 | Frequency, FrequencySetpoint, Waterflow, ActivePower... |
| UNIT_PENSTOCK | 3 | PenstockPressure, PenstockWaterflow, WaterflowCorrectedForHead |
| UNIT_PUMP | 1 | ActivePower |
| UPSTREAM_PLANT | 1 | Waterflow |
| UPSTREAM_PLANT_GENERATOR | 1 | ActivePower |
| UPSTREAM_PLANT_WATER_INTAKE_VALVE | 2 | GatePositionWaterIntake, Waterflow |
| VENTILATION_AIR_CONDITIONNING | 2 | LvRoomTemperature, MvRoomTemperature |
| WATER_INTAKE | 8 | FilterReservoirJunctionWaterLevel, OptimumWaterflow, ReservoirJunctionWaterLevel, UpstreamReservoirWaterIntakeWaterLevel... |
| WATER_INTAKE_CHANNEL | 3 | ChannelWaterflow, GatePositionWaterIntakeChannel, WaterLevel |
| WATER_INTAKE_DESANDER | 12 | DesanderChannelWaterflow, DesanderTransferableWaterflow, NumberValvesToOpenGateSetpoint, Par1V6Waterflow... |
| WATER_INTAKE_PIT | 2 | SpillOutWaterLevel, Waterflow |
| WATER_INTAKE_TARP | 1 | SpillOutWaterflow |
| WATER_INTAKE_VALVE | 2 | GatePositionWaterIntake, Waterflow |
| WEATHER_STATION | 44 | AcCurrentI1, AcCurrentI2, AcCurrentI3, Frequency... |
| WINDFARM | 29 | WindSpeed, ActivePower, WindDirection, AlarmSummary... |
| WIND_TURBINE | 282 | ActiveAlarm, AlarmIntrusion, AlarmSummary_LastAlarmDetail, NacelleAngle... |
| null | 4 | DoorOpen, Humidity, HVACActivated, Temperature |

## 2. Signal Types (categories physiques) -- 14

| SignalType | Nb mesures | Exemples |
|---|---|---|
| other | 262 | ApparentPower, AtmosphericPressure, Aux24vLowBattery, Aux48vLowBattery, AuxCosPhi... |
| temperature | 187 | AcInletTemperature, AcModuleCabinTemperature, AmbientTemperature, AmbientTemperature2, AmbientTemperature3... |
| status | 167 | AcSwitchDisconnectorOpened, AckFaultsStatus, ActiveStatusCodes, ActiveStatusCommandControlValue, ActiveStatusStatusValue... |
| voltage | 69 | 230VacVoltageAbsence, 48VdcVoltageAbsence, AcVoltage31, AcVoltageAvg, AcVoltageN... |
| power_active | 59 | ActivePower, ActivePowerChargeLimitationSetpoint, ActivePowerDischargeLimitationSetpoint, ActivePowerLimit, ActivePowerLimitOn... |
| alarm | 58 | ActiveAlarm, AlarmIntrusion, AlarmSummary_LastAlarmDetail, Alarms.Alm_DefCom, Alarms.wCodeDef... |
| energy | 54 | AuxCommissioningCumulatedActiveEnergy, AuxCommissioningCumulatedReactiveEnergy, CommissioningCumulatedActiveEnergy, ConnectedProducedActiveEnergyDelta10Minutes, ConnectedProducedActiveEnergyDeltaCumulative... |
| power_reactive | 54 | AuxReactivePower, GridRtuReactivePowerLimitationCmd, GridRtuReactivePowerLimitationEndCmd, GridRtuReactivePowerLimitationOff, GridRtuReactivePowerLimitationOn... |
| current | 48 | AcCurrentAvg, AcCurrentI1, AcCurrentI1Pwb1, AcCurrentI1Pwb2, AcCurrentI1Pwb3... |
| angle | 26 | NacelleAngle, PitchAngleBlade, PitchAngleBlade1, PitchAngleBlade2, PitchAngleBlade3... |
| irradiance | 13 | DiffuseHorizontalIrradiance, DirectNormalIrradiance, HorizontalIrradiance, HorizontalIrradiance2, IrradianceExclusionActivated... |
| frequency | 7 | AuxFrequency, Frequency, FrequencySetpoint, GridFrequency, OverfrequencyTrip... |
| wind_speed | 6 | WindSpeed, WindSpeed1TurbulenceIntensity, WindSpeed2TurbulenceIntensity, WindSpeedAnemometer1, WindSpeedAnemometer2... |
| wind_direction | 4 | WindDirection, WindDirection1, WindDirection10s, WindDirection2 |

## 3. Mesures par equipement et type de signal

### ARRAY_BOX (1089 mesures)

**current** (1) : DcCurrent

**irradiance** (1) : RefCellIrradiance

**other** (2) : NbStringOnArrayBox, PowerRatio

**power_active** (1) : DcPower

**power_reactive** (1) : ReactivePower

**temperature** (1) : AmbientTemperature

**unknown** (1081) : DcCurrent1, DcCurrent2, DcCurrentBJ1.1, DcCurrentBJ1.10, DcCurrentBJ1.11, DcCurrentBJ1.12, DcCurrentBJ1.13, DcCurrentBJ1.14, DcCurrentBJ1.2, DcCurrentBJ1.3, DcCurrentBJ1.4, DcCurrentBJ1.5, DcCurrentBJ1.6, DcCurrentBJ1.7, DcCurrentBJ1.8, DcCurrentBJ1.9, DcCurrentBJ10.1, DcCurrentBJ10.10, DcCurrentBJ10.11, DcCurrentBJ10.12, DcCurrentBJ10.13, DcCurrentBJ10.14, DcCurrentBJ10.2, DcCurrentBJ10.3, DcCurrentBJ10.4, DcCurrentBJ10.5, DcCurrentBJ10.6, DcCurrentBJ10.7, DcCurrentBJ10.8, DcCurrentBJ10.9, DcCurrentBJ11.1, DcCurrentBJ11.10, DcCurrentBJ11.11, DcCurrentBJ11.12, DcCurrentBJ11.13, DcCurrentBJ11.14, DcCurrentBJ11.2, DcCurrentBJ11.3, DcCurrentBJ11.4, DcCurrentBJ11.5, DcCurrentBJ11.6, DcCurrentBJ11.7, DcCurrentBJ11.8, DcCurrentBJ11.9, DcCurrentBJ12.1, DcCurrentBJ12.10, DcCurrentBJ12.11, DcCurrentBJ12.12, DcCurrentBJ12.13, DcCurrentBJ12.14, DcCurrentBJ12.2, DcCurrentBJ12.3, DcCurrentBJ12.4, DcCurrentBJ12.5, DcCurrentBJ12.6, DcCurrentBJ12.7, DcCurrentBJ12.8, DcCurrentBJ12.9, DcCurrentBJ13.1, DcCurrentBJ13.10, DcCurrentBJ13.11, DcCurrentBJ13.12, DcCurrentBJ13.13, DcCurrentBJ13.14, DcCurrentBJ13.2, DcCurrentBJ13.3, DcCurrentBJ13.4, DcCurrentBJ13.5, DcCurrentBJ13.6, DcCurrentBJ13.7, DcCurrentBJ13.8, DcCurrentBJ13.9, DcCurrentBJ14.1, DcCurrentBJ14.10, DcCurrentBJ14.11, DcCurrentBJ14.12, DcCurrentBJ14.13, DcCurrentBJ14.14, DcCurrentBJ14.2, DcCurrentBJ14.3, DcCurrentBJ14.4, DcCurrentBJ14.5, DcCurrentBJ14.6, DcCurrentBJ14.7, DcCurrentBJ14.8, DcCurrentBJ14.9, DcCurrentBJ15.1, DcCurrentBJ15.10, DcCurrentBJ15.11, DcCurrentBJ15.12, DcCurrentBJ15.13, DcCurrentBJ15.14, DcCurrentBJ15.2, DcCurrentBJ15.3, DcCurrentBJ15.4, DcCurrentBJ15.5, DcCurrentBJ15.6, DcCurrentBJ15.7, DcCurrentBJ15.8, DcCurrentBJ15.9, DcCurrentBJ16.1, DcCurrentBJ16.10, DcCurrentBJ16.11, DcCurrentBJ16.12, DcCurrentBJ16.13, DcCurrentBJ16.14, DcCurrentBJ16.2, DcCurrentBJ16.3, DcCurrentBJ16.4, DcCurrentBJ16.5, DcCurrentBJ16.6, DcCurrentBJ16.7, DcCurrentBJ16.8, DcCurrentBJ16.9, DcCurrentBJ17.1, DcCurrentBJ17.10, DcCurrentBJ17.11, DcCurrentBJ17.12, DcCurrentBJ17.13, DcCurrentBJ17.14, DcCurrentBJ17.2, DcCurrentBJ17.3, DcCurrentBJ17.4, DcCurrentBJ17.5, DcCurrentBJ17.6, DcCurrentBJ17.7, DcCurrentBJ17.8, DcCurrentBJ17.9, DcCurrentBJ18.1, DcCurrentBJ18.10, DcCurrentBJ18.11, DcCurrentBJ18.12, DcCurrentBJ18.13, DcCurrentBJ18.14, DcCurrentBJ18.2, DcCurrentBJ18.3, DcCurrentBJ18.4, DcCurrentBJ18.5, DcCurrentBJ18.6, DcCurrentBJ18.7, DcCurrentBJ18.8, DcCurrentBJ18.9, DcCurrentBJ19.1, DcCurrentBJ19.10, DcCurrentBJ19.11, DcCurrentBJ19.12, DcCurrentBJ19.13, DcCurrentBJ19.14, DcCurrentBJ19.2, DcCurrentBJ19.3, DcCurrentBJ19.4, DcCurrentBJ19.5, DcCurrentBJ19.6, DcCurrentBJ19.7, DcCurrentBJ19.8, DcCurrentBJ19.9, DcCurrentBJ2.1, DcCurrentBJ2.10, DcCurrentBJ2.11, DcCurrentBJ2.12, DcCurrentBJ2.13, DcCurrentBJ2.14, DcCurrentBJ2.2, DcCurrentBJ2.3, DcCurrentBJ2.4, DcCurrentBJ2.5, DcCurrentBJ2.6, DcCurrentBJ2.7, DcCurrentBJ2.8, DcCurrentBJ2.9, DcCurrentBJ20.1, DcCurrentBJ20.10, DcCurrentBJ20.11, DcCurrentBJ20.12, DcCurrentBJ20.13, DcCurrentBJ20.14, DcCurrentBJ20.2, DcCurrentBJ20.3, DcCurrentBJ20.4, DcCurrentBJ20.5, DcCurrentBJ20.6, DcCurrentBJ20.7, DcCurrentBJ20.8, DcCurrentBJ20.9, DcCurrentBJ21.1, DcCurrentBJ21.10, DcCurrentBJ21.11, DcCurrentBJ21.12, DcCurrentBJ21.13, DcCurrentBJ21.14, DcCurrentBJ21.2, DcCurrentBJ21.3, DcCurrentBJ21.4, DcCurrentBJ21.5, DcCurrentBJ21.6, DcCurrentBJ21.7, DcCurrentBJ21.8, DcCurrentBJ21.9, DcCurrentBJ22.1, DcCurrentBJ22.10, DcCurrentBJ22.11, DcCurrentBJ22.12, DcCurrentBJ22.13, DcCurrentBJ22.14, DcCurrentBJ22.2, DcCurrentBJ22.3, DcCurrentBJ22.4, DcCurrentBJ22.5, DcCurrentBJ22.6, DcCurrentBJ22.7, DcCurrentBJ22.8, DcCurrentBJ22.9, DcCurrentBJ23.1, DcCurrentBJ23.10, DcCurrentBJ23.11, DcCurrentBJ23.12, DcCurrentBJ23.13, DcCurrentBJ23.14, DcCurrentBJ23.2, DcCurrentBJ23.3, DcCurrentBJ23.4, DcCurrentBJ23.5, DcCurrentBJ23.6, DcCurrentBJ23.7, DcCurrentBJ23.8, DcCurrentBJ23.9, DcCurrentBJ24.1, DcCurrentBJ24.10, DcCurrentBJ24.11, DcCurrentBJ24.12, DcCurrentBJ24.13, DcCurrentBJ24.14, DcCurrentBJ24.2, DcCurrentBJ24.3, DcCurrentBJ24.4, DcCurrentBJ24.5, DcCurrentBJ24.6, DcCurrentBJ24.7, DcCurrentBJ24.8, DcCurrentBJ24.9, DcCurrentBJ25.1, DcCurrentBJ25.10, DcCurrentBJ25.11, DcCurrentBJ25.12, DcCurrentBJ25.13, DcCurrentBJ25.14, DcCurrentBJ25.2, DcCurrentBJ25.3, DcCurrentBJ25.4, DcCurrentBJ25.5, DcCurrentBJ25.6, DcCurrentBJ25.7, DcCurrentBJ25.8, DcCurrentBJ25.9, DcCurrentBJ26.1, DcCurrentBJ26.10, DcCurrentBJ26.11, DcCurrentBJ26.12, DcCurrentBJ26.13, DcCurrentBJ26.14, DcCurrentBJ26.2, DcCurrentBJ26.3, DcCurrentBJ26.4, DcCurrentBJ26.5, DcCurrentBJ26.6, DcCurrentBJ26.7, DcCurrentBJ26.8, DcCurrentBJ26.9, DcCurrentBJ27.1, DcCurrentBJ27.10, DcCurrentBJ27.11, DcCurrentBJ27.12, DcCurrentBJ27.13, DcCurrentBJ27.14, DcCurrentBJ27.2, DcCurrentBJ27.3, DcCurrentBJ27.4, DcCurrentBJ27.5, DcCurrentBJ27.6, DcCurrentBJ27.7, DcCurrentBJ27.8, DcCurrentBJ27.9, DcCurrentBJ28.1, DcCurrentBJ28.10, DcCurrentBJ28.11, DcCurrentBJ28.12, DcCurrentBJ28.13, DcCurrentBJ28.14, DcCurrentBJ28.2, DcCurrentBJ28.3, DcCurrentBJ28.4, DcCurrentBJ28.5, DcCurrentBJ28.6, DcCurrentBJ28.7, DcCurrentBJ28.8, DcCurrentBJ28.9, DcCurrentBJ29.1, DcCurrentBJ29.10, DcCurrentBJ29.11, DcCurrentBJ29.12, DcCurrentBJ29.13, DcCurrentBJ29.14, DcCurrentBJ29.2, DcCurrentBJ29.3, DcCurrentBJ29.4, DcCurrentBJ29.5, DcCurrentBJ29.6, DcCurrentBJ29.7, DcCurrentBJ29.8, DcCurrentBJ29.9, DcCurrentBJ3.1, DcCurrentBJ3.10, DcCurrentBJ3.11, DcCurrentBJ3.12, DcCurrentBJ3.13, DcCurrentBJ3.14, DcCurrentBJ3.2, DcCurrentBJ3.3, DcCurrentBJ3.4, DcCurrentBJ3.5, DcCurrentBJ3.6, DcCurrentBJ3.7, DcCurrentBJ3.8, DcCurrentBJ3.9, DcCurrentBJ30.1, DcCurrentBJ30.10, DcCurrentBJ30.11, DcCurrentBJ30.12, DcCurrentBJ30.13, DcCurrentBJ30.14, DcCurrentBJ30.2, DcCurrentBJ30.3, DcCurrentBJ30.4, DcCurrentBJ30.5, DcCurrentBJ30.6, DcCurrentBJ30.7, DcCurrentBJ30.8, DcCurrentBJ30.9, DcCurrentBJ31.1, DcCurrentBJ31.10, DcCurrentBJ31.11, DcCurrentBJ31.12, DcCurrentBJ31.13, DcCurrentBJ31.14, DcCurrentBJ31.2, DcCurrentBJ31.3, DcCurrentBJ31.4, DcCurrentBJ31.5, DcCurrentBJ31.6, DcCurrentBJ31.7, DcCurrentBJ31.8, DcCurrentBJ31.9, DcCurrentBJ32.1, DcCurrentBJ32.10, DcCurrentBJ32.11, DcCurrentBJ32.12, DcCurrentBJ32.13, DcCurrentBJ32.14, DcCurrentBJ32.2, DcCurrentBJ32.3, DcCurrentBJ32.4, DcCurrentBJ32.5, DcCurrentBJ32.6, DcCurrentBJ32.7, DcCurrentBJ32.8, DcCurrentBJ32.9, DcCurrentBJ33.1, DcCurrentBJ33.10, DcCurrentBJ33.11, DcCurrentBJ33.12, DcCurrentBJ33.13, DcCurrentBJ33.14, DcCurrentBJ33.2, DcCurrentBJ33.3, DcCurrentBJ33.4, DcCurrentBJ33.5, DcCurrentBJ33.6, DcCurrentBJ33.7, DcCurrentBJ33.8, DcCurrentBJ33.9, DcCurrentBJ35.1, DcCurrentBJ35.10, DcCurrentBJ35.11, DcCurrentBJ35.12, DcCurrentBJ35.13, DcCurrentBJ35.14, DcCurrentBJ35.2, DcCurrentBJ35.3, DcCurrentBJ35.4, DcCurrentBJ35.5, DcCurrentBJ35.6, DcCurrentBJ35.7, DcCurrentBJ35.8, DcCurrentBJ35.9, DcCurrentBJ36.1, DcCurrentBJ36.10, DcCurrentBJ36.11, DcCurrentBJ36.12, DcCurrentBJ36.13, DcCurrentBJ36.14, DcCurrentBJ36.2, DcCurrentBJ36.3, DcCurrentBJ36.4, DcCurrentBJ36.5, DcCurrentBJ36.6, DcCurrentBJ36.7, DcCurrentBJ36.8, DcCurrentBJ36.9, DcCurrentBJ37.1, DcCurrentBJ37.10, DcCurrentBJ37.11, DcCurrentBJ37.12, DcCurrentBJ37.13, DcCurrentBJ37.14, DcCurrentBJ37.2, DcCurrentBJ37.3, DcCurrentBJ37.4, DcCurrentBJ37.5, DcCurrentBJ37.6, DcCurrentBJ37.7, DcCurrentBJ37.8, DcCurrentBJ37.9, DcCurrentBJ38.1, DcCurrentBJ38.10, DcCurrentBJ38.11, DcCurrentBJ38.12, DcCurrentBJ38.13, DcCurrentBJ38.14, DcCurrentBJ38.2, DcCurrentBJ38.3, DcCurrentBJ38.4, DcCurrentBJ38.5, DcCurrentBJ38.6, DcCurrentBJ38.7, DcCurrentBJ38.8, DcCurrentBJ38.9, DcCurrentBJ39.1, DcCurrentBJ39.10, DcCurrentBJ39.11, DcCurrentBJ39.12, DcCurrentBJ39.13, DcCurrentBJ39.14, DcCurrentBJ39.2, DcCurrentBJ39.3, DcCurrentBJ39.4, DcCurrentBJ39.5, DcCurrentBJ39.6, DcCurrentBJ39.7, DcCurrentBJ39.8, DcCurrentBJ39.9, DcCurrentBJ4.1, DcCurrentBJ4.10, DcCurrentBJ4.11, DcCurrentBJ4.12, DcCurrentBJ4.13, DcCurrentBJ4.14, DcCurrentBJ4.2, DcCurrentBJ4.3, DcCurrentBJ4.4, DcCurrentBJ4.5, DcCurrentBJ4.6, DcCurrentBJ4.7, DcCurrentBJ4.8, DcCurrentBJ4.9, DcCurrentBJ40.1, DcCurrentBJ40.10, DcCurrentBJ40.11, DcCurrentBJ40.12, DcCurrentBJ40.13, DcCurrentBJ40.14, DcCurrentBJ40.2, DcCurrentBJ40.3, DcCurrentBJ40.4, DcCurrentBJ40.5, DcCurrentBJ40.6, DcCurrentBJ40.7, DcCurrentBJ40.8, DcCurrentBJ40.9, DcCurrentBJ41.1, DcCurrentBJ41.10, DcCurrentBJ41.11, DcCurrentBJ41.12, DcCurrentBJ41.13, DcCurrentBJ41.14, DcCurrentBJ41.2, DcCurrentBJ41.3, DcCurrentBJ41.4, DcCurrentBJ41.5, DcCurrentBJ41.6, DcCurrentBJ41.7, DcCurrentBJ41.8, DcCurrentBJ41.9, DcCurrentBJ42.1, DcCurrentBJ42.10, DcCurrentBJ42.11, DcCurrentBJ42.12, DcCurrentBJ42.13, DcCurrentBJ42.14, DcCurrentBJ42.2, DcCurrentBJ42.3, DcCurrentBJ42.4, DcCurrentBJ42.5, DcCurrentBJ42.6, DcCurrentBJ42.7, DcCurrentBJ42.8, DcCurrentBJ42.9, DcCurrentBJ43.1, DcCurrentBJ43.10, DcCurrentBJ43.11, DcCurrentBJ43.12, DcCurrentBJ43.13, DcCurrentBJ43.14, DcCurrentBJ43.2, DcCurrentBJ43.3, DcCurrentBJ43.4, DcCurrentBJ43.5, DcCurrentBJ43.6, DcCurrentBJ43.7, DcCurrentBJ43.8, DcCurrentBJ43.9, DcCurrentBJ44.1, DcCurrentBJ44.10, DcCurrentBJ44.11, DcCurrentBJ44.12, DcCurrentBJ44.13, DcCurrentBJ44.14, DcCurrentBJ44.2, DcCurrentBJ44.3, DcCurrentBJ44.4, DcCurrentBJ44.5, DcCurrentBJ44.6, DcCurrentBJ44.7, DcCurrentBJ44.8, DcCurrentBJ44.9, DcCurrentBJ45.1, DcCurrentBJ45.10, DcCurrentBJ45.11, DcCurrentBJ45.12, DcCurrentBJ45.13, DcCurrentBJ45.14, DcCurrentBJ45.2, DcCurrentBJ45.3, DcCurrentBJ45.4, DcCurrentBJ45.5, DcCurrentBJ45.6, DcCurrentBJ45.7, DcCurrentBJ45.8, DcCurrentBJ45.9, DcCurrentBJ46.1, DcCurrentBJ46.10, DcCurrentBJ46.11, DcCurrentBJ46.12, DcCurrentBJ46.13, DcCurrentBJ46.14, DcCurrentBJ46.2, DcCurrentBJ46.3, DcCurrentBJ46.4, DcCurrentBJ46.5, DcCurrentBJ46.6, DcCurrentBJ46.7, DcCurrentBJ46.8, DcCurrentBJ46.9, DcCurrentBJ47.1, DcCurrentBJ47.10, DcCurrentBJ47.11, DcCurrentBJ47.12, DcCurrentBJ47.13, DcCurrentBJ47.14, DcCurrentBJ47.2, DcCurrentBJ47.3, DcCurrentBJ47.4, DcCurrentBJ47.5, DcCurrentBJ47.6, DcCurrentBJ47.7, DcCurrentBJ47.8, DcCurrentBJ47.9, DcCurrentBJ48.1, DcCurrentBJ48.10, DcCurrentBJ48.11, DcCurrentBJ48.12, DcCurrentBJ48.13, DcCurrentBJ48.14, DcCurrentBJ48.2, DcCurrentBJ48.3, DcCurrentBJ48.4, DcCurrentBJ48.5, DcCurrentBJ48.6, DcCurrentBJ48.7, DcCurrentBJ48.8, DcCurrentBJ48.9, DcCurrentBJ49.1, DcCurrentBJ49.10, DcCurrentBJ49.11, DcCurrentBJ49.12, DcCurrentBJ49.13, DcCurrentBJ49.14, DcCurrentBJ49.2, DcCurrentBJ49.3, DcCurrentBJ49.4, DcCurrentBJ49.5, DcCurrentBJ49.6, DcCurrentBJ49.7, DcCurrentBJ49.8, DcCurrentBJ49.9, DcCurrentBJ5.1, DcCurrentBJ5.10, DcCurrentBJ5.11, DcCurrentBJ5.12, DcCurrentBJ5.13, DcCurrentBJ5.14, DcCurrentBJ5.2, DcCurrentBJ5.3, DcCurrentBJ5.4, DcCurrentBJ5.5, DcCurrentBJ5.6, DcCurrentBJ5.7, DcCurrentBJ5.8, DcCurrentBJ5.9, DcCurrentBJ50.1, DcCurrentBJ50.10, DcCurrentBJ50.11, DcCurrentBJ50.12, DcCurrentBJ50.13, DcCurrentBJ50.14, DcCurrentBJ50.2, DcCurrentBJ50.3, DcCurrentBJ50.4, DcCurrentBJ50.5, DcCurrentBJ50.6, DcCurrentBJ50.7, DcCurrentBJ50.8, DcCurrentBJ50.9, DcCurrentBJ51.1, DcCurrentBJ51.10, DcCurrentBJ51.11, DcCurrentBJ51.12, DcCurrentBJ51.13, DcCurrentBJ51.14, DcCurrentBJ51.2, DcCurrentBJ51.3, DcCurrentBJ51.4, DcCurrentBJ51.5, DcCurrentBJ51.6, DcCurrentBJ51.7, DcCurrentBJ51.8, DcCurrentBJ51.9, DcCurrentBJ52.1, DcCurrentBJ52.10, DcCurrentBJ52.11, DcCurrentBJ52.12, DcCurrentBJ52.13, DcCurrentBJ52.14, DcCurrentBJ52.2, DcCurrentBJ52.3, DcCurrentBJ52.4, DcCurrentBJ52.5, DcCurrentBJ52.6, DcCurrentBJ52.7, DcCurrentBJ52.8, DcCurrentBJ52.9, DcCurrentBJ53.1, DcCurrentBJ53.10, DcCurrentBJ53.11, DcCurrentBJ53.12, DcCurrentBJ53.13, DcCurrentBJ53.14, DcCurrentBJ53.2, DcCurrentBJ53.3, DcCurrentBJ53.4, DcCurrentBJ53.5, DcCurrentBJ53.6, DcCurrentBJ53.7, DcCurrentBJ53.8, DcCurrentBJ53.9, DcCurrentBJ54.1, DcCurrentBJ54.10, DcCurrentBJ54.11, DcCurrentBJ54.12, DcCurrentBJ54.13, DcCurrentBJ54.14, DcCurrentBJ54.2, DcCurrentBJ54.3, DcCurrentBJ54.4, DcCurrentBJ54.5, DcCurrentBJ54.6, DcCurrentBJ54.7, DcCurrentBJ54.8, DcCurrentBJ54.9, DcCurrentBJ55.1, DcCurrentBJ55.10, DcCurrentBJ55.11, DcCurrentBJ55.12, DcCurrentBJ55.13, DcCurrentBJ55.14, DcCurrentBJ55.2, DcCurrentBJ55.3, DcCurrentBJ55.4, DcCurrentBJ55.5, DcCurrentBJ55.6, DcCurrentBJ55.7, DcCurrentBJ55.8, DcCurrentBJ55.9, DcCurrentBJ56.1, DcCurrentBJ56.10, DcCurrentBJ56.11, DcCurrentBJ56.12, DcCurrentBJ56.13, DcCurrentBJ56.14, DcCurrentBJ56.2, DcCurrentBJ56.3, DcCurrentBJ56.4, DcCurrentBJ56.5, DcCurrentBJ56.6, DcCurrentBJ56.7, DcCurrentBJ56.8, DcCurrentBJ56.9, DcCurrentBJ57.1, DcCurrentBJ57.10, DcCurrentBJ57.11, DcCurrentBJ57.12, DcCurrentBJ57.13, DcCurrentBJ57.14, DcCurrentBJ57.2, DcCurrentBJ57.3, DcCurrentBJ57.4, DcCurrentBJ57.5, DcCurrentBJ57.6, DcCurrentBJ57.7, DcCurrentBJ57.8, DcCurrentBJ57.9, DcCurrentBJ58.1, DcCurrentBJ58.10, DcCurrentBJ58.11, DcCurrentBJ58.12, DcCurrentBJ58.13, DcCurrentBJ58.14, DcCurrentBJ58.2, DcCurrentBJ58.3, DcCurrentBJ58.4, DcCurrentBJ58.5, DcCurrentBJ58.6, DcCurrentBJ58.7, DcCurrentBJ58.8, DcCurrentBJ58.9, DcCurrentBJ59.1, DcCurrentBJ59.10, DcCurrentBJ59.11, DcCurrentBJ59.12, DcCurrentBJ59.13, DcCurrentBJ59.14, DcCurrentBJ59.2, DcCurrentBJ59.3, DcCurrentBJ59.4, DcCurrentBJ59.5, DcCurrentBJ59.6, DcCurrentBJ59.7, DcCurrentBJ59.8, DcCurrentBJ59.9, DcCurrentBJ6.1, DcCurrentBJ6.10, DcCurrentBJ6.11, DcCurrentBJ6.12, DcCurrentBJ6.13, DcCurrentBJ6.14, DcCurrentBJ6.2, DcCurrentBJ6.3, DcCurrentBJ6.4, DcCurrentBJ6.5, DcCurrentBJ6.6, DcCurrentBJ6.7, DcCurrentBJ6.8, DcCurrentBJ6.9, DcCurrentBJ60.1, DcCurrentBJ60.10, DcCurrentBJ60.11, DcCurrentBJ60.12, DcCurrentBJ60.13, DcCurrentBJ60.14, DcCurrentBJ60.2, DcCurrentBJ60.3, DcCurrentBJ60.4, DcCurrentBJ60.5, DcCurrentBJ60.6, DcCurrentBJ60.7, DcCurrentBJ60.8, DcCurrentBJ60.9, DcCurrentBJ61.1, DcCurrentBJ61.10, DcCurrentBJ61.11, DcCurrentBJ61.12, DcCurrentBJ61.13, DcCurrentBJ61.14, DcCurrentBJ61.2, DcCurrentBJ61.3, DcCurrentBJ61.4, DcCurrentBJ61.5, DcCurrentBJ61.6, DcCurrentBJ61.7, DcCurrentBJ61.8, DcCurrentBJ61.9, DcCurrentBJ62.1, DcCurrentBJ62.10, DcCurrentBJ62.11, DcCurrentBJ62.12, DcCurrentBJ62.13, DcCurrentBJ62.14, DcCurrentBJ62.2, DcCurrentBJ62.3, DcCurrentBJ62.4, DcCurrentBJ62.5, DcCurrentBJ62.6, DcCurrentBJ62.7, DcCurrentBJ62.8, DcCurrentBJ62.9, DcCurrentBJ63.1, DcCurrentBJ63.10, DcCurrentBJ63.11, DcCurrentBJ63.12, DcCurrentBJ63.13, DcCurrentBJ63.14, DcCurrentBJ63.2, DcCurrentBJ63.3, DcCurrentBJ63.4, DcCurrentBJ63.5, DcCurrentBJ63.6, DcCurrentBJ63.7, DcCurrentBJ63.8, DcCurrentBJ63.9, DcCurrentBJ64.1, DcCurrentBJ64.10, DcCurrentBJ64.11, DcCurrentBJ64.12, DcCurrentBJ64.13, DcCurrentBJ64.14, DcCurrentBJ64.2, DcCurrentBJ64.3, DcCurrentBJ64.4, DcCurrentBJ64.5, DcCurrentBJ64.6, DcCurrentBJ64.7, DcCurrentBJ64.8, DcCurrentBJ64.9, DcCurrentBJ65.1, DcCurrentBJ65.10, DcCurrentBJ65.11, DcCurrentBJ65.12, DcCurrentBJ65.13, DcCurrentBJ65.14, DcCurrentBJ65.2, DcCurrentBJ65.3, DcCurrentBJ65.4, DcCurrentBJ65.5, DcCurrentBJ65.6, DcCurrentBJ65.7, DcCurrentBJ65.8, DcCurrentBJ65.9, DcCurrentBJ66.1, DcCurrentBJ66.10, DcCurrentBJ66.11, DcCurrentBJ66.12, DcCurrentBJ66.13, DcCurrentBJ66.14, DcCurrentBJ66.2, DcCurrentBJ66.3, DcCurrentBJ66.4, DcCurrentBJ66.5, DcCurrentBJ66.6, DcCurrentBJ66.7, DcCurrentBJ66.8, DcCurrentBJ66.9, DcCurrentBJ67.1, DcCurrentBJ67.10, DcCurrentBJ67.11, DcCurrentBJ67.12, DcCurrentBJ67.13, DcCurrentBJ67.14, DcCurrentBJ67.2, DcCurrentBJ67.3, DcCurrentBJ67.4, DcCurrentBJ67.5, DcCurrentBJ67.6, DcCurrentBJ67.7, DcCurrentBJ67.8, DcCurrentBJ67.9, DcCurrentBJ68.1, DcCurrentBJ68.10, DcCurrentBJ68.11, DcCurrentBJ68.12, DcCurrentBJ68.13, DcCurrentBJ68.14, DcCurrentBJ68.2, DcCurrentBJ68.3, DcCurrentBJ68.4, DcCurrentBJ68.5, DcCurrentBJ68.6, DcCurrentBJ68.7, DcCurrentBJ68.8, DcCurrentBJ68.9, DcCurrentBJ69.1, DcCurrentBJ69.10, DcCurrentBJ69.11, DcCurrentBJ69.12, DcCurrentBJ69.13, DcCurrentBJ69.14, DcCurrentBJ69.2, DcCurrentBJ69.3, DcCurrentBJ69.4, DcCurrentBJ69.5, DcCurrentBJ69.6, DcCurrentBJ69.7, DcCurrentBJ69.8, DcCurrentBJ69.9, DcCurrentBJ7.1, DcCurrentBJ7.10, DcCurrentBJ7.11, DcCurrentBJ7.12, DcCurrentBJ7.13, DcCurrentBJ7.14, DcCurrentBJ7.2, DcCurrentBJ7.3, DcCurrentBJ7.4, DcCurrentBJ7.5, DcCurrentBJ7.6, DcCurrentBJ7.7, DcCurrentBJ7.8, DcCurrentBJ7.9, DcCurrentBJ70.1, DcCurrentBJ70.10, DcCurrentBJ70.11, DcCurrentBJ70.12, DcCurrentBJ70.13, DcCurrentBJ70.14, DcCurrentBJ70.2, DcCurrentBJ70.3, DcCurrentBJ70.4, DcCurrentBJ70.5, DcCurrentBJ70.6, DcCurrentBJ70.7, DcCurrentBJ70.8, DcCurrentBJ70.9, DcCurrentBJ71.1, DcCurrentBJ71.10, DcCurrentBJ71.11, DcCurrentBJ71.12, DcCurrentBJ71.13, DcCurrentBJ71.14, DcCurrentBJ71.2, DcCurrentBJ71.3, DcCurrentBJ71.4, DcCurrentBJ71.5, DcCurrentBJ71.6, DcCurrentBJ71.7, DcCurrentBJ71.8, DcCurrentBJ71.9, DcCurrentBJ72.1, DcCurrentBJ72.10, DcCurrentBJ72.11, DcCurrentBJ72.12, DcCurrentBJ72.13, DcCurrentBJ72.14, DcCurrentBJ72.2, DcCurrentBJ72.3, DcCurrentBJ72.4, DcCurrentBJ72.5, DcCurrentBJ72.6, DcCurrentBJ72.7, DcCurrentBJ72.8, DcCurrentBJ72.9, DcCurrentBJ73.1, DcCurrentBJ73.10, DcCurrentBJ73.11, DcCurrentBJ73.12, DcCurrentBJ73.13, DcCurrentBJ73.14, DcCurrentBJ73.2, DcCurrentBJ73.3, DcCurrentBJ73.4, DcCurrentBJ73.5, DcCurrentBJ73.6, DcCurrentBJ73.7, DcCurrentBJ73.8, DcCurrentBJ73.9, DcCurrentBJ74.1, DcCurrentBJ74.10, DcCurrentBJ74.11, DcCurrentBJ74.12, DcCurrentBJ74.13, DcCurrentBJ74.14, DcCurrentBJ74.2, DcCurrentBJ74.3, DcCurrentBJ74.4, DcCurrentBJ74.5, DcCurrentBJ74.6, DcCurrentBJ74.7, DcCurrentBJ74.8, DcCurrentBJ74.9, DcCurrentBJ75.1, DcCurrentBJ75.10, DcCurrentBJ75.11, DcCurrentBJ75.12, DcCurrentBJ75.13, DcCurrentBJ75.14, DcCurrentBJ75.2, DcCurrentBJ75.3, DcCurrentBJ75.4, DcCurrentBJ75.5, DcCurrentBJ75.6, DcCurrentBJ75.7, DcCurrentBJ75.8, DcCurrentBJ75.9, DcCurrentBJ76.1, DcCurrentBJ76.10, DcCurrentBJ76.11, DcCurrentBJ76.12, DcCurrentBJ76.13, DcCurrentBJ76.14, DcCurrentBJ76.2, DcCurrentBJ76.3, DcCurrentBJ76.4, DcCurrentBJ76.5, DcCurrentBJ76.6, DcCurrentBJ76.7, DcCurrentBJ76.8, DcCurrentBJ76.9, DcCurrentBJ77.1, DcCurrentBJ77.10, DcCurrentBJ77.11, DcCurrentBJ77.12, DcCurrentBJ77.13, DcCurrentBJ77.14, DcCurrentBJ77.2, DcCurrentBJ77.3, DcCurrentBJ77.4, DcCurrentBJ77.5, DcCurrentBJ77.6, DcCurrentBJ77.7, DcCurrentBJ77.8, DcCurrentBJ77.9, DcCurrentBJ78.1, DcCurrentBJ78.10, DcCurrentBJ78.11, DcCurrentBJ78.12, DcCurrentBJ78.13, DcCurrentBJ78.14, DcCurrentBJ78.2, DcCurrentBJ78.3, DcCurrentBJ78.4, DcCurrentBJ78.5, DcCurrentBJ78.6, DcCurrentBJ78.7, DcCurrentBJ78.8, DcCurrentBJ78.9, DcCurrentBJ8.1, DcCurrentBJ8.10, DcCurrentBJ8.11, DcCurrentBJ8.12, DcCurrentBJ8.13, DcCurrentBJ8.14, DcCurrentBJ8.2, DcCurrentBJ8.3, DcCurrentBJ8.4, DcCurrentBJ8.5, DcCurrentBJ8.6, DcCurrentBJ8.7, DcCurrentBJ8.8, DcCurrentBJ8.9, DcCurrentBJ9.1, DcCurrentBJ9.10, DcCurrentBJ9.11, DcCurrentBJ9.12, DcCurrentBJ9.13, DcCurrentBJ9.14, DcCurrentBJ9.2, DcCurrentBJ9.3, DcCurrentBJ9.4, DcCurrentBJ9.5, DcCurrentBJ9.6, DcCurrentBJ9.7, DcCurrentBJ9.8, DcCurrentBJ9.9, NbStringFailure

**voltage** (1) : DcVoltage

### AUXILIARY (3 mesures)

**energy** (1) : AuxCommissioningCumulatedActiveEnergy

**other** (1) : HVACActivated

**power_active** (1) : AuxActivePower

### AUX_MEDIUM_VOLTAGE_FEEDER (19 mesures)

**current** (4) : AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN

**frequency** (1) : Frequency

**other** (2) : ApparentPower, CosPhi

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**status** (4) : LocalControlMode, RemoteControlMode, SwitchClosed, SwitchOpened

**voltage** (6) : AcVoltageU12, AcVoltageU1N, AcVoltageU23, AcVoltageU2N, AcVoltageU31, AcVoltageU3N

### AUX_MV_CIRCUIT_BREAKER (2 mesures)

**status** (2) : CircuitBreakerClosed, CircuitBreakerOpened

### AUX_MV_DOUBLE_TRANSFORMER (1 mesures)

**temperature** (1) : MvWindingTemperatureAlarm

### AUX_MV_SWITCHING_DEVICE_DISCONNECTOR (2 mesures)

**status** (2) : DisconnectorClosed, DisconnectorOpened

### AUX_MV_SWITCHING_DEVICE_FUSE (1 mesures)

**other** (1) : BlowFuse

### AUX_MV_SWITCHING_DEVICE_GROUND (2 mesures)

**status** (2) : EarthingSwitchClosed, EarthingSwitchOpened

### AUX_MV_SWITCHING_DEVICE_SWITCH (2 mesures)

**status** (2) : SwitchClosed, SwitchOpened

### BATTERY_BANK (11 mesures)

**current** (1) : DcCurrent

**other** (2) : BatteryChargeLevel, NumberOfRacksConnected

**power_active** (1) : DcPower

**temperature** (4) : MaxCellTemperature, MinCellTemperature, ModuleTemperature, Temperature

**voltage** (3) : DcVoltage, MaxCellVoltage, MinCellVoltage

### CAP_MEDIUM_VOLTAGE_FEEDER (19 mesures)

**current** (4) : AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN

**frequency** (1) : Frequency

**other** (2) : ApparentPower, CosPhi

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**status** (4) : LocalControlMode, RemoteControlMode, SwitchClosed, SwitchOpened

**voltage** (6) : AcVoltageU12, AcVoltageU1N, AcVoltageU23, AcVoltageU2N, AcVoltageU31, AcVoltageU3N

### CAP_MV_CAPACITOR_BANK (5 mesures)

**other** (1) : CapacitorBankControlReset

**status** (4) : CapacitorBankControlAutoModeActivated, CapacitorBankControlManualModeActivated, CapacitorBankControlStarted, CapacitorBankControlStopped

### CAP_MV_CIRCUIT_BREAKER (2 mesures)

**status** (2) : CircuitBreakerClosed, CircuitBreakerOpened

### CAP_MV_SWITCHING_DEVICE_DISCONNECTOR (2 mesures)

**status** (2) : DisconnectorClosed, DisconnectorOpened

### CAP_MV_SWITCHING_DEVICE_FUSE (1 mesures)

**other** (1) : BlowFuse

### CAP_MV_SWITCHING_DEVICE_GROUND (2 mesures)

**status** (2) : EarthingSwitchClosed, EarthingSwitchOpened

### CAP_MV_SWITCHING_DEVICE_SWITCH (2 mesures)

**status** (2) : SwitchClosed, SwitchOpened

### CONTROL_MODE (2 mesures)

**status** (2) : LocalControlMode, SpecialOperatingModeOn

### DAM (2 mesures)

**other** (2) : WaterLevel, WaterLevel2

### DAM_RESERVOIR (5 mesures)

**other** (5) : FillingLevel, MaximumHeight, MinimumHeight, SpillwayWaterflow, WaterLevel

### ELECTRICAL_SUBSTATION (8 mesures)

**alarm** (2) : Alarms.Alm_DefCom, LossSf6Alarm

**other** (6) : LvRoomSurgeArrester, RebootBoxEthernet, RebootVpn, SurgeArrester, WatchdogEthernetSwitch, WatchdogEthernetSwitch2

### ELEC_SUBSTATION_DOOR (3 mesures)

**other** (2) : LvRoomIntrusion, MvRoomIntrusion

**unknown** (1) : RoomTransformerIntrusion

### ELEC_SUBSTATION_ELECTRICAL_METER (18 mesures)

**current** (3) : AcCurrentI1, AcCurrentI2, AcCurrentI3

**energy** (4) : ConsumedActiveEnergy10Minutes, DemandedReactiveEnergy10Minutes, NetProducedActiveEnergy10Minutes, SuppliedReactiveEnergy10Minutes

**frequency** (1) : GridFrequency

**other** (2) : ApparentPower, CosPhi

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**voltage** (6) : AcVoltageU12, AcVoltageU23, AcVoltageU31, AcVoltageV1, AcVoltageV2, AcVoltageV3

### EMERGENCY_STOP (3 mesures)

**status** (3) : ExternalLvRoomEmergencyStop, LvRoomEmergencyStop, MvRoomEmergencyStop

### ETH_MEDIUM_VOLTAGE_FEEDER (13 mesures)

**current** (4) : AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN

**frequency** (1) : Frequency

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**voltage** (6) : AcVoltageU12, AcVoltageU1N, AcVoltageU23, AcVoltageU2N, AcVoltageU31, AcVoltageU3N

### ETH_MV_CIRCUIT_BREAKER (2 mesures)

**status** (2) : CircuitBreakerClosed, CircuitBreakerOpened

### ETH_MV_SWITCHING_DEVICE_DISCONNECTOR (2 mesures)

**status** (2) : DisconnectorClosed, DisconnectorOpened

### ETH_MV_SWITCHING_DEVICE_FUSE (1 mesures)

**other** (1) : BlowFuse

### ETH_MV_SWITCHING_DEVICE_GROUND (2 mesures)

**status** (2) : EarthingSwitchClosed, EarthingSwitchOpened

### FD_MEDIUM_VOLTAGE_FEEDER (19 mesures)

**current** (4) : AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN

**frequency** (1) : Frequency

**other** (2) : ApparentPower, CosPhi

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**status** (4) : LocalControlMode, RemoteControlMode, SwitchClosed, SwitchOpened

**voltage** (6) : AcVoltageU12, AcVoltageU1N, AcVoltageU23, AcVoltageU2N, AcVoltageU31, AcVoltageU3N

### FD_MV_CIRCUIT_BREAKER (3 mesures)

**status** (3) : CircuitBreakerClosed, CircuitBreakerOpened, DisconnectorOpened

### FD_MV_SWITCHING_DEVICE_DISCONNECTOR (3 mesures)

**other** (1) : LocalControlActivated

**status** (2) : DisconnectorClosed, DisconnectorOpened

### FD_MV_SWITCHING_DEVICE_FUSE (1 mesures)

**other** (1) : BlowFuse

### FD_MV_SWITCHING_DEVICE_GROUND (2 mesures)

**status** (2) : EarthingSwitchClosed, EarthingSwitchOpened

### FD_MV_SWITCHING_DEVICE_SWITCH (4 mesures)

**other** (1) : LocalControlActivated

**status** (2) : SwitchClosed, SwitchOpened

**unknown** (1) : Pas de tag DARWIN

### FEEDER (19 mesures)

**alarm** (1) : CircuitBreakerTrip

**current** (4) : AcCurrentI1, AcCurrentI2, AcCurrentI3, MeanCurrent

**frequency** (1) : Frequency

**other** (1) : ApparentPower

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**status** (3) : CircuitBreakerClosed, CircuitBreakerClosingCmd, CircuitBreakerOpened

**voltage** (7) : AcVoltageU12, AcVoltageU1N, AcVoltageU23, AcVoltageU2N, AcVoltageU31, AcVoltageU3N, MeanVoltage

### FIRE_PROTECTION_ROOM (3 mesures)

**alarm** (3) : LvRoomFireAlarm, MvRoomFireAlarm, TransformerRoomFireAlarm

### FLTI_MEDIUM_VOLTAGE_FEEDER (13 mesures)

**current** (4) : AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN

**frequency** (1) : Frequency

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**voltage** (6) : AcVoltageU12, AcVoltageU1N, AcVoltageU23, AcVoltageU2N, AcVoltageU31, AcVoltageU3N

### FLTI_MV_CIRCUIT_BREAKER (2 mesures)

**status** (2) : CircuitBreakerClosed, CircuitBreakerOpened

### FLTI_MV_SWITCHING_DEVICE_DISCONNECTOR (2 mesures)

**status** (2) : DisconnectorClosed, DisconnectorOpened

### FLTI_MV_SWITCHING_DEVICE_FUSE (1 mesures)

**other** (1) : BlowFuse

### FLTI_MV_SWITCHING_DEVICE_GROUND (2 mesures)

**status** (2) : EarthingSwitchClosed, EarthingSwitchOpened

### FLTI_MV_SWITCHING_DEVICE_SWITCH (2 mesures)

**status** (2) : SwitchClosed, SwitchOpened

### FLTO_MEDIUM_VOLTAGE_FEEDER (13 mesures)

**current** (4) : AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN

**frequency** (1) : Frequency

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**voltage** (6) : AcVoltageU12, AcVoltageU1N, AcVoltageU23, AcVoltageU2N, AcVoltageU31, AcVoltageU3N

### FLTO_MV_CIRCUIT_BREAKER (2 mesures)

**status** (2) : CircuitBreakerClosed, CircuitBreakerOpened

### FLTO_MV_SWITCHING_DEVICE_DISCONNECTOR (2 mesures)

**status** (2) : DisconnectorClosed, DisconnectorOpened

### FLTO_MV_SWITCHING_DEVICE_FUSE (1 mesures)

**other** (1) : BlowFuse

### FLTO_MV_SWITCHING_DEVICE_GROUND (2 mesures)

**status** (2) : EarthingSwitchClosed, EarthingSwitchOpened

### FLTO_MV_SWITCHING_DEVICE_SWITCH (2 mesures)

**status** (2) : SwitchClosed, SwitchOpened

### FOREBAY (10 mesures)

**other** (10) : AverageWaterflow24h, FillingDuration, MaximumAvailableWaterflow, RemainingTimeBeforeProgram, ReservoirEntryWaterflow, ReservoirVolume, VolumeToEmpty, VolumeToFill, WaterLevel, Waterflow

### GENERATOR (25 mesures)

**other** (6) : VibrationsPositionAxialUpperBearingSupport, VibrationsPositionRadialLowerBearingSupport, VibrationsPositionRadialUpperBearingSupport, VibrationsSpeedRadialGeneratorBearing, VibrationsSpeedRadialLowerGeneratorBearing, VibrationsSpeedRadialUpperGeneratorBearing

**temperature** (19) : BearingShellOilTemperatureLowerGenerator, BearingShellOilTemperatureUpperGenerator, BearingShellTemperatureGenerator, BearingShellTemperatureGeneratorDownstream1, BearingShellTemperatureGeneratorDownstream2, BearingShellTemperatureGeneratorUpstream1, BearingShellTemperatureGeneratorUpstream2, BearingShellTemperatureLowerGenerator, BearingShellTemperatureLowerGeneratorBearing, BearingShellTemperatureUpperGenerator, BearingShellTemperatureUpperGeneratorBearing, MainThrustBearingOilTemperature, MainThrustBearingTemperature, OilTemperatureDownstreamGenerator, OilTemperatureGenerator, OilTemperatureUpstreamGenerator, StatorTemperature, StatorTemperature1, StatorTemperature2

### GRID_MEDIUM_VOLTAGE_FEEDER (14 mesures)

**current** (4) : AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN

**frequency** (1) : Frequency

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**voltage** (7) : AcVoltageN, AcVoltageU12, AcVoltageU1N, AcVoltageU23, AcVoltageU2N, AcVoltageU31, AcVoltageU3N

### GRID_MV_CIRCUIT_BREAKER (2 mesures)

**status** (2) : CircuitBreakerClosed, CircuitBreakerOpened

### GRID_MV_SWITCHING_DEVICE_DISCONNECTOR (2 mesures)

**status** (2) : DisconnectorClosed, DisconnectorOpened

### GRID_MV_SWITCHING_DEVICE_FUSE (1 mesures)

**other** (1) : BlowFuse

### GRID_MV_SWITCHING_DEVICE_GROUND (2 mesures)

**status** (2) : EarthingSwitchClosed, EarthingSwitchOpened

### GRID_MV_SWITCHING_DEVICE_SWITCH (2 mesures)

**status** (2) : SwitchClosed, SwitchOpened

### GRID_STATION (165 mesures)

**current** (4) : AcCurrentI1, AcCurrentI2, AcCurrentI3, MeanCurrent

**energy** (21) : AuxCommissioningCumulatedActiveEnergy, CommissioningCumulatedActiveEnergy, ConnectedProducedActiveEnergyDelta10Minutes, ConnectedProducedActiveEnergyStar10Minutes, ConsumedActiveEnergy10Minutes, ConsumedActiveEnergyCumulative, DailyCumulatedActiveEnergy, DemandedReactiveEnergy10Minutes, DemandedReactiveEnergyCumulative, DisconnectedProducedActiveEnergy10Minutes, DisconnectedProducedActiveEnergyCumulative, DisconnectedSuppliedReactiveEnergy10Minutes, DisconnectedSuppliedReactiveEnergyCumulative, NetProducedActiveEnergy10Minutes, NetProducedActiveEnergyCumulative, NetSuppliedReactiveEnergy10Minutes, NetSuppliedReactiveEnergyCumulative, ProducedActiveEnergy10Minutes, ProducedActiveEnergyCumulative, SuppliedReactiveEnergy10Minutes, SuppliedReactiveEnergyCumulative

**frequency** (3) : Frequency, FrequencySetpoint, GridFrequency

**irradiance** (1) : TiltedIrradiance

**other** (22) : ApparentPower, AtmosphericPressure, BatteryChargeLevel, ChargingCapacity, ControllerVersion, CosPhi, CosPhiLimitationSetpointGrid, CosPhiLimitationSetpointLocal, CosPhiLimitationSetpointRemoteCentre, CosPhiSetpoint, DischargingCapacity, GridOperationTime, GridRtuConnectAuthorizationOn, GridRtuConnectWaitingAuthorizationOn, GridRtuFarmConnectedToGrid, GridRtuFarmDisconnectedToGrid, Humidity, LocalControlActivated, RemoteCentreControlActivated, SelectorCcrCenaceActivated, TanPhi, TanPhiGridSetpoint

**power_active** (31) : ActivePower, ActivePowerChargeLimitationSetpoint, ActivePowerDischargeLimitationSetpoint, ActivePowerLimitationActivated, ActivePowerLimitationAutoModeActivated, ActivePowerLimitationControlAutoModeCmd, ActivePowerLimitationGrid, ActivePowerLimitationGridModeActivated, ActivePowerLimitationGridModeCmd, ActivePowerLimitationLocalModeActivated, ActivePowerLimitationLocalModeCmd, ActivePowerLimitationRemoteCentreModeActivated, ActivePowerLimitationRemoteCentreModeCmd, ActivePowerLimitationSetpoint, ActivePowerLimitationSetpointAuto, ActivePowerLimitationSetpointGrid, ActivePowerLimitationSetpointLocal, ActivePowerLimitationSetpointRemoteCentre, ActivePowerRampDownSetpoint, ActivePowerRampDownSetpointCmd, ActivePowerRampUpSetpoint, ActivePowerRampUpSetpointCmd, ActivePowerSetpoint, ActivePowerWithdraw, AuxActivePower, GridRtuActivePowerLimitationCmd, GridRtuActivePowerLimitationOff, GridRtuActivePowerLimitationOn, GridRtuActivePowerLimitationReqFromGU, GridRtuActivePowerLimitationSetPoint, TheoreticalActivePower

**power_reactive** (36) : GridRtuReactivePowerLimitationCmd, GridRtuReactivePowerLimitationOff, GridRtuReactivePowerLimitationOn, GridRtuReactivePowerLimitationReqFromGU, GridRtuReactivePowerLimitationSetPoint, ReactivePower, ReactivePowerChargeLimitationSetpoint, ReactivePowerDischargeLimitationSetpoint, ReactivePowerLimitationActivated, ReactivePowerLimitationGridModeActivated, ReactivePowerLimitationGridModeCmd, ReactivePowerLimitationLocalModeActivated, ReactivePowerLimitationLocalModeCmd, ReactivePowerLimitationNightControlAutoModeActivated, ReactivePowerLimitationNightControlAutoModeCmd, ReactivePowerLimitationNightControlManualModeActivated, ReactivePowerLimitationNightControlManualModeCmd, ReactivePowerLimitationNightControlReset, ReactivePowerLimitationNightControlResetCmd, ReactivePowerLimitationNightControlStartCmd, ReactivePowerLimitationNightControlStarted, ReactivePowerLimitationNightControlStopCmd, ReactivePowerLimitationNightControlStopped, ReactivePowerLimitationRemoteCentreModeActivated, ReactivePowerLimitationRemoteCentreModeCmd, ReactivePowerLimitationSetpoint, ReactivePowerLimitationSetpointGrid, ReactivePowerLimitationSetpointLocal, ReactivePowerLimitationSetpointNightControl, ReactivePowerLimitationSetpointRemoteCentre, ReactivePowerLimitationSetpointRemoteCentreCmd, ReactivePowerModeCosPhiActivated, ReactivePowerModeQActivated, ReactivePowerModeVoltageActivated, ReactivePowerModesCmd, ReactivePowerSetpoint

**status** (15) : CosPhiLimitationSetpointRemoteCentreCmd, GridRtuDisconnectionStartCmdGridRequest, GridRtuDisconnectionStopCmdGridRequest, GridRtuEmergencyStartCmdGridRequest, GridRtuEmergencyStopCmdGridRequest, InverterStartCmd, InverterStopCmd, LocalControlCmd, ManualModeActivated, NumberOfInvertersStarted, NumberOfInvertersStopped, OperationMode, RemoteCentreControlCmd, SelectorCcrCenaceCmd, StateOfChargeEnergy

**temperature** (8) : AmbientTemperature, ModuleTemperature, TransformerOilTemperature, TransformerRoomTemperature, TransformerTemperature, TransformerTemperaturePhase1, TransformerTemperaturePhase2, TransformerTemperaturePhase3

**unknown** (11) : ActivePowerLimitationSetpointRemoteCentreCmd, ActivePowerRegulationGridModeActivated, ActivePowerRegulationSetpointGrid, InverterStarted, ReactivePowerLimitationSetpointNightControlCmd, ReactivePowerModeCosPhiCmd, ReactivePowerModeQCmd, ReactivePowerModeVoltageCmd, ResetCmd, SelectorRemoteLocalActivated, SelectorRemoteLocalCmd

**voltage** (13) : AcVoltageAvg, AcVoltageN, AcVoltageU12, AcVoltageU12LimitationSetpointGrid, AcVoltageU12LimitationSetpointLocal, AcVoltageU23, AcVoltageU31, AcVoltageV1, AcVoltageV2, AcVoltageV3, VoltageLimitationSetpoint, VoltageLimitationSetpointRemoteCentre, VoltageLimitationSetpointRemoteCentreCmd

### GROUP (1 mesures)

**power_active** (1) : ActivePower

### GTE_PROTECTION (2 mesures)

**alarm** (1) : MainCbProtectionRelayGteTrip

**other** (1) : MainCbProtectionRelayGteTooLong

### HYDRAULIC_GROUP (7 mesures)

**other** (4) : EdgeLifeWord, HydaulicGroupAverageWaterflow, LifeWord, TotalLakeVolume

**power_active** (3) : ActivePower, MarginCapacityActivePower, PowerPurchaseAgreementActivePower

### HYDRAULIC_POWER_UNIT (1 mesures)

**temperature** (1) : OilTemperatureGuideVanes

### INTERMEDIATE_WATER_INTAKE (2 mesures)

**other** (2) : WaterLevel, Waterflow

### INVERTER (288 mesures)

**alarm** (23) : Alarms.Alm_DefCom, Alarms.wCodeDef, ContingencyFault, DefaultCode, Error, ErrorAcGrid, ErrorCode, ErrorDcRange, ErrorInverter, ErrorUnknown, Fault, InverterAl1, InverterAl2, InverterAl3, InverterAl4, InverterAlarm1, InverterAlarm2, InverterAlarm3, InverterFaulted, InverterModbusCommError, InverterWarning, ModbusCommError, TechnicalFault

**current** (25) : AcCurrentAvg, AcCurrentI1, AcCurrentI1Pwb1, AcCurrentI1Pwb2, AcCurrentI1Pwb3, AcCurrentI1Pwb4, AcCurrentI2, AcCurrentI2Pwb1, AcCurrentI2Pwb2, AcCurrentI2Pwb3, AcCurrentI2Pwb4, AcCurrentI3, AcCurrentI3Pwb1, AcCurrentI3Pwb2, AcCurrentI3Pwb3, AcCurrentI3Pwb4, Currentfault, Currentstatus, Currentwarning, DcCurrent, GroundCurrent, InverterCurrentFault, InverterCurrentWarning, PowerBlock1DcCurrent, PowerBlock2DcCurrent

**energy** (2) : CommissioningCumulatedActiveEnergy, DailyCumulatedActiveEnergy

**frequency** (1) : Frequency

**irradiance** (1) : RefCellIrradiance

**other** (32) : ApparentPower, CabinHumidity, ComFailure, CosPhi, CosPhiPwb1, CosPhiPwb2, CosPhiPwb3, CosPhiPwb4, DoorOpen, Humidity, InsulationResistance, InverterDefaut, InverterDerating, InverterEfficiency, InverterOnOff, InverterRunSt, InverterSt, InverterW01B03, InverterW02B08, InverterWCodeDef, InverterWarn, KOC, LvRoomIntrusion, NbStringOnArrayBox, PowerFactor, PowerRatio, Reset, RmsFilterI1, RmsFilterI2, RmsFilterI3, RunSt, TanPhi

**power_active** (20) : ActivePower, ActivePowerLimit, ActivePowerLimitOn, ActivePowerLimitSetPoint, ActivePowerLimitationActivated, ActivePowerLimitationAutoModeActivated, ActivePowerLimitationLocalModeActivated, ActivePowerLimitationManualModeActivated, ActivePowerLimitationSetpoint, ActivePowerLimitationSetpointRemoteCentre, ActivePowerPwb1, ActivePowerPwb2, ActivePowerPwb3, ActivePowerPwb4, ActivePowerSetPoint, ActivePowerSetpoint, DcPower, PowerBlock1DcPower, PowerBlock2DcPower, TheoreticalActivePower

**power_reactive** (19) : ReactivePower, ReactivePower1Dep, ReactivePower2Dep, ReactivePower3Dep, ReactivePowerLimit, ReactivePowerLimitationActivated, ReactivePowerLimitationAutoModeActivated, ReactivePowerLimitationLocalModeActivated, ReactivePowerLimitationManualModeActivated, ReactivePowerLimitationSetpoint, ReactivePowerPwb1, ReactivePowerPwb2, ReactivePowerPwb3, ReactivePowerPwb4, ReactivePowerR, ReactivePowerS, ReactivePowerSetPoint, ReactivePowerSetpoint, ReactivePowerT

**status** (67) : AcSwitchDisconnectorOpened, AckFaultsStatus, Alarms.wStateOem, AutoModeActivated, AuxMainCbCircuitBreakerOpened, CommFailStatus, Control.StartCmd, Control.StopCmd, EarthingSwitchOpened, EstimatedStringFailuresStatus, FaultStatus, FaultWord1Status, FaultWord2Status, InternalStatus, InverterInvMode, InverterMode, InverterOpeStSrcPwb1, InverterOpeStSrcPwb2, InverterOpeStSrcPwb3, InverterOpeStSrcPwb4, InverterOverallAlarmState, InverterSleepMode, InverterStateOEM, InverterStateOn, InverterStatus, ManualModeActivated, OpeSt, OpeStHigh1, OpeStHigh2, OpeStHigh3, OpeStHigh4, OpeStLow1, OpeStLow2, OpeStLow3, OpeStLow4, OperatingStateUnknown, OperatingStateWaitForAcGrid, OperatingStateWaitForElectricity, OperatingStateWarning, OverallAlarmState, OverallWorkState, PSFaultStatus, PowerBlock1Status, PowerBlock2Status, RemoteIOCommFailStatus, StartStatus, Started, StateWarning, Status, StatusFreezeStatus, StatusInvCircuitBreakerOpened, StatusMaintenanceStatus, StatusRunStatus, StatusStandbyStatus, StatusState, StatusStopStatus, StopStatus, Stopped, SwitchCommFailStatus, SwitchDisconnectorClosed, TransformerLowOilAlarmStatus, TransformerOverPressureAlarmStatus, TransformerOverPressureTripStatus, UPSFaultStatus, ValueFreezeStatus, WarningWord1Status, WarningWord2Status

**temperature** (35) : AcInletTemperature, AcModuleCabinTemperature, AmbientTemperature, AmbientTemperature2, AmbientTemperature3, CabinTemperature, CoilTemperature, CpuTemperature, DewTemperature, OutsideTemperature, StackAmbientTemperature, Temperature, Temperature 1, Temperature1, Temperature1Avg, Temperature1Pwb1, Temperature1Pwb2, Temperature1Pwb3, Temperature1Pwb4, Temperature2, Temperature2Avg, Temperature2Pwb1, Temperature2Pwb2, Temperature2Pwb3, Temperature2Pwb4, Temperature3, Temperature3Avg, TemperatureL1, TemperatureL2, TemperatureL3, TransformerOverTempAlarmStatus, TransformerOverTempTripStatus, TransformerTemperature1, TransformerTemperature2, TransformerTemperature3

**unknown** (34) : AlarmSummary, CommissioningCummulatedActiveEnergy, Condition, CurrentEventNumber, DCCurrent, DCPower, DCVoltage, DefaultCode1, DefaultCode2, DefaultCode3, DefaultCode4, InverterCurrentStatus, InverterInvStatus, InverterModule1AlarmState1, InverterModule1FaultState1, InverterModule1FaultState2, InverterModule1Faulted, InverterModule1NodeState1, InverterModule1NodeState2, InverterModule1WorkState, InverterModuleFault1, InverterModuleFault2, InverterModuleWorkStateDecimal1, InverterModuleWorkStateDecimal2, InverterOverallWorkState, InverterStateOem, InverterStatusOem, InverterStatus_STS, InverterWState, InverterWStateOem, OperatingState, ReactivePowerLimitSetPoint, RecommendedAction, wStateStatus

**voltage** (29) : AcVoltage31, AcVoltageU12, AcVoltageU23, AcVoltageU31, AcVoltageV1, AcVoltageV1Pwb1, AcVoltageV1Pwb2, AcVoltageV1Pwb3, AcVoltageV1Pwb4, AcVoltageV2, AcVoltageV2Pwb1, AcVoltageV2Pwb2, AcVoltageV2Pwb3, AcVoltageV2Pwb4, AcVoltageV3, AcVoltageV3Pwb1, AcVoltageV3Pwb2, AcVoltageV3Pwb3, AcVoltageV3Pwb4, BusEarthVoltage, DcVoltage, DcVoltagePwb1, DcVoltagePwb2, DcVoltagePwb3, DcVoltagePwb4, EarthBusVoltage, OperatingStateWaitForPvVoltage, PowerBlock1DcVoltage, PowerBlock2DcVoltage

### INVERTER_BESS (13 mesures)

**current** (2) : AcCurrentRMS, DcCurrent

**energy** (1) : CumulativeEnergyConsumed

**other** (1) : PowerFactor

**power_active** (2) : ActivePower, DcPower

**power_reactive** (1) : ReactivePower

**status** (2) : WorkingStatus, WorkingStatus2

**voltage** (4) : AcVoltageRMS, AcVoltageRMS2, DcVoltage, DcVoltage2

### INVERTER_BESS_PV (46 mesures)

**current** (7) : AcCurrentAvg, AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentRMS, DcCurrent, GroundCurrent

**energy** (3) : CommissioningCumulatedActiveEnergy, CumulativeEnergyConsumed, DailyCumulatedActiveEnergy

**frequency** (1) : Frequency

**other** (6) : ApparentPower, CosPhi, DoorOpen, InsulationResistance, PowerFactor, TanPhi

**power_active** (4) : ActivePower, ActivePowerLimitationActivated, ActivePowerLimitationSetpoint, DcPower

**power_reactive** (2) : ReactivePower, ReactivePowerSetpoint

**status** (3) : SwitchDisconnectorClosed, WorkingStatus, WorkingStatus2

**temperature** (8) : AmbientTemperature, AmbientTemperature2, CoilTemperature, CpuTemperature, StackAmbientTemperature, TemperatureL1, TemperatureL2, TemperatureL3

**voltage** (12) : AcVoltageRMS, AcVoltageRMS2, AcVoltageU12, AcVoltageU23, AcVoltageU31, AcVoltageV1, AcVoltageV2, AcVoltageV3, BusEarthVoltage, DcVoltage, DcVoltage2, EarthBusVoltage

### ITS (225 mesures)

**alarm** (30) : Aux24vFaultSynthesis, Aux48vFaultSynthesis, AuxAlarm, AuxFaultSynthesis, AuxLvAcFaultSynthesis, AuxMainCbCircuitBreakerFault, AuxMainCbFaultSynthesis, CircuitBreakerTrip, F20MvSwitchTrip, Fault, FireAlarm, GasPressureTemperatureRelayGasStop, GasPressureTemperatureRelayTemperatureStop, GasPressureTemperatureRelayTemperatureWarning, InsulationMonitoringDeviceWarning, InverterAlarm1, InverterAlarm2, InverterAlarm3, InverterFaulted, InverterModbusCommError, LvRoomFireAlarm, ModbusCommError, ModuleFaulted, MvRoomFireAlarm, OverPowerTrip, ProtectionRelayFault, TrackerAlert, TransformerOilLevelError, TransformerRoomFireAlarm, WatchdogEthernetSwitch2

**angle** (2) : TrackerAngle, TrackerSetpointAngle

**current** (16) : AcCurrentAvg, AcCurrentI1, AcCurrentI2, AcCurrentI3, AuxAcCurrent, Currentfault, Currentstatus, Currentwarning, DcCurrent, GroundCurrent, InverterCurrentFault, InverterCurrentWarning, MeanCurrent, PowerBlock1DcCurrent, PowerBlock2DcCurrent, TrackerMotorCurrent

**energy** (4) : AuxCommissioningCumulatedActiveEnergy, AuxCommissioningCumulatedReactiveEnergy, CommissioningCumulatedActiveEnergy, DailyCumulatedActiveEnergy

**frequency** (2) : AuxFrequency, Frequency

**irradiance** (7) : HorizontalIrradiance, HorizontalIrradiance2, RefCellIrradiance, RefCellIrradiance2, ReflectedHorizontalIrradiance, ReflectedTiltedIrradiance, TiltedIrradiance

**other** (37) : ApparentPower, AtmosphericPressure, Aux24vLowBattery, Aux48vLowBattery, AuxCosPhi, AuxLvAcLowBattery, BatteryChargeLevel, BlowFuse, BypassBattery, BypassFailure, CabinHumidity, CosPhi, EarthingSwitchOpen, Hygrometry, InsulationResistance, Intrusion, InverterDerating, InverterIntrusion, InverterOutput, InverterSt, LastUpdateTime, LvRoomIntrusion, MvIntrusion, MvRoomIntrusion, PowerFactor, Rainfall, SnowHeight, TrackerMode, TransformerOverPressure, Ups1LowBattery, Ups1PowerOk, Ups1ReadyOk, Ups2PowerOk, Ups2ReadyOk, UpsFailure, UpsRedundOk, WatchdogEthernetSwitch

**power_active** (8) : ActivePower, ActivePowerLimitationActivated, ActivePowerLimitationSetpoint, ActivePowerSetPoint, AuxActivePower, DcPower, PowerBlock1DcPower, PowerBlock2DcPower

**power_reactive** (4) : AuxReactivePower, ReactivePower, ReactivePowerLimitationSetpoint, ReactivePowerSetPoint

**status** (33) : Aux24vCircuitBreakerOpened, Aux24vRunningOnBattery, Aux48vCircuitBreakerOpened, Aux48vRunningOnBattery, AuxLvAcCircuitBreakerOpened, AuxLvAcRunningOnBattery, AuxMainCbCircuitBreakerOpened, CircuitBreakerClosed, CircuitBreakerLocalMode, CircuitBreakerOpened, EarthingSwitchClosed, EarthingSwitchOpened, ExternalLvRoomEmergencyStop, InsulationMonitoringDeviceStop, InverterOverallAlarmState, InverterSleepMode, InverterStatus, LvRoomEmergencyStop, ModuleAlarmState, ModuleFaultState, ModuleNodeState, ModuleWorkState, MvRoomEmergencyStop, OperationState, OverallAlarmState, OverallWorkState, PowerBlock1Status, PowerBlock2Status, State, SwitchDisconnectorClosed, SwitchDisconnectorLocalMode, SwitchDisconnectorOpened, TrackerStatus

**temperature** (29) : AcInletTemperature, AcModuleCabinTemperature, AmbientTemperature, AmbientTemperature2, CabinTemperature, ElectricalCabinetTemperatureAlarm, GasPressureTemperatureRelayPressureStop, L1IGBT1Temperature, L1IGBT2Temperature, L1IGBT3Temperature, L2IGBT1Temperature, L2IGBT2Temperature, L2IGBT3Temperature, L3IGBT1Temperature, L3IGBT2Temperature, L3IGBT3Temperature, LvRoomTemperature, ModuleTemperature, MvRoomTemperature, Temperature, TemperatureExclusionActivated, TransformerGasPressureTemperatureAlarm, TransformerOilTemperature, TransformerOverTemperature, TransformerOverTemperatureAlarm, TransformerTemperature1, TransformerTemperature2, TransformerTemperature3, TransformerWindingTemperature

**unknown** (35) : BreakClosing, ConfirmOpening, EarthingSwitchOpenedMA1G1, EarthingSwitchOpenedMA1G2, EarthingSwitchOpenedMA1G3, EarthingSwitchOpenedMA1G4, EarthingSwitchOpenedMA1G5, EarthingSwitchOpenedMA1G6, EarthingSwitchOpenedMA2G1, EarthingSwitchOpenedMA2G2, EarthingSwitchOpenedMA2G3, EarthingSwitchOpenedMA2G4, EarthingSwitchOpenedMA2G5, EarthingSwitchOpenedMA2G6, EarthingSwitchOpenedMA3G1, EarthingSwitchOpenedMA3G2, EarthingSwitchOpenedMA3G3, EarthingSwitchOpenedMA3G4, EarthingSwitchOpenedMA3G5, EarthingSwitchOpenedMA3G6, EarthingSwitchOpenedMA4G1, EarthingSwitchOpenedMA4G2, EarthingSwitchOpenedMA4G3, EarthingSwitchOpenedMA4G4, EarthingSwitchOpenedMA4G5, EarthingSwitchOpenedMA4G6, EarthingSwitchOpenedMA5G1, EarthingSwitchOpenedMA5G2, EarthingSwitchOpenedMA5G3, EarthingSwitchOpenedMA5G4, EarthingSwitchOpenedMA5G5, EarthingSwitchOpenedMA5G6, OverCurrent, SwitchErrorTracker, ThermalOverload

**voltage** (16) : AcVoltageU12, AcVoltageU23, AcVoltageU31, AcVoltageV1, AcVoltageV2, AcVoltageV3, Aux24vVoltagePresence, Aux48vVoltagePresence, AuxAcVoltage, AuxLvAcVoltagePresence, BusEarthVoltage, DcVoltage, MvVacVoltageAbsence, PowerBlock1DcVoltage, PowerBlock2DcVoltage, Ups230VacVoltageAbsence

**wind_direction** (1) : WindDirection

**wind_speed** (1) : WindSpeed

### ITS_BESS (6 mesures)

**other** (1) : DoorOpen

**status** (1) : OperationMode

**temperature** (1) : Temperature

**voltage** (3) : AcVoltageV1, AcVoltageV2, AcVoltageV3

### ITS_BESS_PV (36 mesures)

**current** (5) : AcCurrentAvg, AcCurrentI1, AcCurrentI2, AcCurrentI3, MeanCurrent

**energy** (1) : CommissioningCumulatedActiveEnergy

**frequency** (1) : Frequency

**irradiance** (3) : HorizontalIrradiance, RefCellIrradiance, TiltedIrradiance

**other** (4) : BlowFuse, CosPhi, DoorOpen, Intrusion

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**status** (10) : CircuitBreakerClosed, CircuitBreakerLocalMode, CircuitBreakerOpened, EarthingSwitchClosed, EarthingSwitchOpened, EmergencyStop, OperationMode, SwitchDisconnectorClosed, SwitchDisconnectorLocalMode, SwitchDisconnectorOpened

**temperature** (4) : ModuleTemperature, Temperature, TransformerOilTemperature, TransformerWindingTemperature

**voltage** (6) : AcVoltageU12, AcVoltageU23, AcVoltageU31, AcVoltageV1, AcVoltageV2, AcVoltageV3

### ITS_DOOR (6 mesures)

**alarm** (2) : TransformerGasPressureTemperatureAlarm, TransformerOverTemperatureAlarm

**other** (3) : LvRoomIntrusion, MvRoomIntrusion, TransformerRoomIntrusion

**power_active** (1) : ActivePower

### ITS_SWITCHGEAR (27 mesures)

**alarm** (6) : Aux48vFaultSynthesis, AuxMainCbFaultSynthesis, LvRoomFireAlarm, MvRoomFireAlarm, TransformerGasPressureTemperatureAlarm, TransformerOverTemperatureAlarm

**other** (3) : Aux48vLowBattery, BlowFuse, EarthingSwitchOpen

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**status** (16) : Aux48vRunningOnBattery, AuxMainCbCircuitBreakerOpened, CircuitBreakerClosingCmd, CircuitBreakerOpened, CircuitBreakerOpeningCmd, DisconnectorOpened, EarthingSwitchOpened, LocalControlMode, LvRoomEmergencyStop, MvRoomEmergencyStop, StatusSwitchDisconnectorOpened, SwitchDisconnectorClosed, SwitchDisconnectorClosingCmd, SwitchDisconnectorLocalMode, SwitchDisconnectorOpened, SwitchDisconnectorOpeningCmd

### ITS_SWITCHGEAR_LINE (7 mesures)

**status** (7) : CircuitBreakerClosed, CircuitBreakerClosingCmd, CircuitBreakerOpened, CircuitBreakerOpeningCmd, EarthingSwitchClosed, SwitchDisconnectorClosed, SwitchDisconnectorOpened

### ITS_TRANSFORMER (2 mesures)

**alarm** (2) : TransformerGasPressureTemperatureAlarm, TransformerOverTemperatureAlarm

### LAKE (2 mesures)

**other** (2) : DownstreamWaterflow, Volume

### LINE_EHV_CIRCUIT_BREAKER (2 mesures)

**status** (2) : CircuitBreakerClosed, CircuitBreakerOpened

### LINE_EHV_SWITCHING_DEVICE_DISCONNECTOR (2 mesures)

**status** (2) : DisconnectorClosed, DisconnectorOpened

### LINE_EHV_SWITCHING_DEVICE_FUSE (1 mesures)

**other** (1) : BlowFuse

### LINE_EHV_SWITCHING_DEVICE_GROUND (2 mesures)

**status** (2) : EarthingSwitchClosed, EarthingSwitchOpened

### LINE_EXTRA_HIGH_VOLTAGE_FEEDER (14 mesures)

**current** (4) : AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN

**frequency** (1) : Frequency

**other** (1) : ApparentPower

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**voltage** (6) : AcVoltageU12, AcVoltageU1N, AcVoltageU23, AcVoltageU2N, AcVoltageU31, AcVoltageU3N

### LINE_HIGH_VOLTAGE_FEEDER (14 mesures)

**current** (4) : AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN

**frequency** (1) : Frequency

**other** (1) : ApparentPower

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**voltage** (6) : AcVoltageU12, AcVoltageU1N, AcVoltageU23, AcVoltageU2N, AcVoltageU31, AcVoltageU3N

### LINE_HV_CIRCUIT_BREAKER (2 mesures)

**status** (2) : CircuitBreakerClosed, CircuitBreakerOpened

### LINE_HV_SWITCHING_DEVICE_DISCONNECTOR (2 mesures)

**status** (2) : DisconnectorClosed, DisconnectorOpened

### LINE_HV_SWITCHING_DEVICE_FUSE (1 mesures)

**other** (1) : BlowFuse

### LINE_HV_SWITCHING_DEVICE_GROUND (2 mesures)

**status** (2) : EarthingSwitchClosed, EarthingSwitchOpened

### LINK_MEDIUM_VOLTAGE_FEEDER (14 mesures)

**current** (4) : AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN

**frequency** (1) : Frequency

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**voltage** (7) : AcVoltageN, AcVoltageU12, AcVoltageU1N, AcVoltageU23, AcVoltageU2N, AcVoltageU31, AcVoltageU3N

### LINK_MV_CIRCUIT_BREAKER (2 mesures)

**status** (2) : CircuitBreakerClosed, CircuitBreakerOpened

### LINK_MV_SWITCHING_DEVICE_DISCONNECTOR (2 mesures)

**status** (2) : DisconnectorClosed, DisconnectorOpened

### LINK_MV_SWITCHING_DEVICE_FUSE (1 mesures)

**other** (1) : BlowFuse

### LINK_MV_SWITCHING_DEVICE_GROUND (2 mesures)

**status** (2) : EarthingSwitchClosed, EarthingSwitchOpened

### LINK_MV_SWITCHING_DEVICE_SWITCH (2 mesures)

**status** (2) : SwitchClosed, SwitchOpened

### LOW_LEVEL_RESERVOIR (1 mesures)

**other** (1) : WaterLevel

### LOW_VOLTAGE (10 mesures)

**status** (2) : CircuitBreakerClosed, CircuitBreakerOpened

**temperature** (1) : ElectricalCabinetTemperatureAlarm

**voltage** (7) : 230VacVoltageAbsence, AcVoltageU12, AcVoltageU1N, AcVoltageU23, AcVoltageU2N, AcVoltageU31, AcVoltageU3N

### MEDIUM_VOLTAGE (1 mesures)

**voltage** (1) : MvVacVoltageAbsence

### MOTOR (3 mesures)

**temperature** (3) : LowerThrustBearingTemperatureMotor, ThrustBearingShellTemperature, UpperThrustBearingTemperatureMotor

### MTR_MEDIUM_VOLTAGE_FEEDER (14 mesures)

**current** (4) : AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN

**frequency** (1) : Frequency

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**voltage** (7) : AcVoltageN, AcVoltageU12, AcVoltageU1N, AcVoltageU23, AcVoltageU2N, AcVoltageU31, AcVoltageU3N

### MTR_MV_CIRCUIT_BREAKER (2 mesures)

**status** (2) : CircuitBreakerClosed, CircuitBreakerOpened

### MTR_MV_SWITCHING_DEVICE_DISCONNECTOR (2 mesures)

**status** (2) : DisconnectorClosed, DisconnectorOpened

### MTR_MV_SWITCHING_DEVICE_FUSE (1 mesures)

**other** (1) : BlowFuse

### MTR_MV_SWITCHING_DEVICE_GROUND (2 mesures)

**status** (2) : EarthingSwitchClosed, EarthingSwitchOpened

### MTR_MV_SWITCHING_DEVICE_SWITCH (3 mesures)

**status** (3) : DisconnectorOpened, SwitchClosed, SwitchOpened

### NEEDLE_VALVE (1 mesures)

**other** (1) : NeedleValvePosition

### OVERCURRENT_PROTECTION (1 mesures)

**current** (1) : InstantOvercurrentTrip

### OVERPOWER_PROTECTION (1 mesures)

**alarm** (1) : OverPowerTrip

### PLANT (15 mesures)

**other** (6) : InstantaneousPumpingWaterflow, LevelSetpoint, PumpingWaterflow, Rainfall, Waterflow, WaterflowSetpoint

**power_active** (6) : ActivePower, ActivePowerSetpoint, CalculatedActivePowerSetpoint, ConfirmedLockedRemoteControlActivePowerSetpoint, LockedRemoteControlActivePowerSetpoint, PumpingActivePower

**power_reactive** (2) : ReactivePower, ReactivePowerSetpoint

**temperature** (1) : TurbineRoomTemperature

### PLANT_PENSTOCK (5 mesures)

**other** (5) : DownstreamWaterflow, PenstockPressure, PenstockWaterflow, UpstreamWaterflow, WaterflowCorrectedForHead

### PLANT_PENSTOCK_BACKFLOW (1 mesures)

**other** (1) : PenstockPressure

### POWERBLOCK (144 mesures)

**alarm** (1) : ModuleFaulted

**current** (17) : AcCurrentAvg, AcCurrentI1, AcCurrentI1Pwb1, AcCurrentI1Pwb2, AcCurrentI1Pwb3, AcCurrentI1Pwb4, AcCurrentI2, AcCurrentI2Pwb1, AcCurrentI2Pwb2, AcCurrentI2Pwb3, AcCurrentI2Pwb4, AcCurrentI3, AcCurrentI3Pwb1, AcCurrentI3Pwb2, AcCurrentI3Pwb3, AcCurrentI3Pwb4, DcCurrent

**energy** (2) : CommissioningCumulatedActiveEnergy, DailyCumulatedActiveEnergy

**frequency** (1) : Frequency

**other** (14) : ApparentPower, CosPhi, CosPhiPwb1, CosPhiPwb2, CosPhiPwb3, CosPhiPwb4, FanSpeedLevel, InverterAl1, InverterAl2, InverterAl3, InverterAl4, InverterRunSt, InverterWarn, RunSt

**power_active** (8) : ActivePower, ActivePowerLimitationSetpoint, ActivePowerPwb1, ActivePowerPwb2, ActivePowerPwb3, ActivePowerPwb4, ActivePowerSetPoint, DcPower

**power_reactive** (6) : ReactivePower, ReactivePowerPwb1, ReactivePowerPwb2, ReactivePowerPwb3, ReactivePowerPwb4, ReactivePowerSetPoint

**status** (11) : AcSwitchDisconnectorOpened, AuxLvAcCircuitBreakerOpened, CircuitBreakerOpened, DcSwitchDisconnectorClosed, InverterOpeStSrcPwb1, InverterOpeStSrcPwb2, InverterOpeStSrcPwb3, InverterOpeStSrcPwb4, ModuleWorkState, OpeSt, SwitchDisconnectorClosed

**temperature** (40) : AmbientTemperature, CabinTemperature, CapacitorTemperature, CapacitorTemperature2, CoilTemperature, ControlBoardTemperature, IgbtTemperature, InductorTemperature1, InductorTemperature2, L1IGBT1Temperature, L1IGBT2Temperature, L1IGBT3Temperature, L1IgbtTemperature1, L1IgbtTemperature2, L1IgbtTemperature3, L2IGBT1Temperature, L2IGBT2Temperature, L2IGBT3Temperature, L2IgbtTemperature1, L2IgbtTemperature2, L2IgbtTemperature3, L3IGBT1Temperature, L3IGBT2Temperature, L3IGBT3Temperature, L3IgbtTemperature1, L3IgbtTemperature2, L3IgbtTemperature3, StackAmbientTemperature, Temperature, Temperature1Pwb1, Temperature1Pwb2, Temperature1Pwb3, Temperature1Pwb4, Temperature2Pwb1, Temperature2Pwb2, Temperature2Pwb3, Temperature2Pwb4, TemperatureL1, TemperatureL2, TemperatureL3

**unknown** (21) : InverterModule1AlarmState1, InverterModule1FaultState1, InverterModule1FaultState2, InverterModule1Faulted, InverterModule1NodeState1, InverterModule1NodeState2, InverterModule1WorkState, L1IGBTTemperature1, L1IGBTTemperature2, L1IGBTTemperature3, L2IGBTTemperature1, L2IGBTTemperature2, L2IGBTTemperature3, L3IGBTTemperature1, L3IGBTTemperature2, L3IGBTTemperature3, ModuleAlarmState1, ModuleFaultState1, ModuleFaultState2, ModuleNodeState1, ModuleNodeState2

**voltage** (23) : AcVoltageU12, AcVoltageU23, AcVoltageU31, AcVoltageV1, AcVoltageV1Pwb1, AcVoltageV1Pwb2, AcVoltageV1Pwb3, AcVoltageV1Pwb4, AcVoltageV2, AcVoltageV2Pwb1, AcVoltageV2Pwb2, AcVoltageV2Pwb3, AcVoltageV2Pwb4, AcVoltageV3, AcVoltageV3Pwb1, AcVoltageV3Pwb2, AcVoltageV3Pwb3, AcVoltageV3Pwb4, DcVoltage, DcVoltagePwb1, DcVoltagePwb2, DcVoltagePwb3, DcVoltagePwb4

### POWERPLANT (4 mesures)

**frequency** (1) : Frequency

**other** (1) : Waterflow

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

### PROTECTION (68 mesures)

**alarm** (5) : Alarms.Alm_DefCom, MainCbProtectionRelayC13_100Trip, MainCbProtectionRelayGteTrip, OverPowerTrip, OverpowerTrip

**current** (9) : AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN, InstantOvercurrentTrip, OwnerMeterAcCurrentI1, OwnerMeterAcCurrentI2, OwnerMeterAcCurrentI3, ZeroSeqCurrentTrip

**energy** (20) : GridMeterCommisCumulActiveEnergyInjected, GridMeterCommisCumulActiveEnergyWithdraw, GridMeterCommisCumulReactiveEnergyInjected, GridMeterCommisCumulReactiveEnergyWithdraw, GridMeterDailyCumulActiveEnergyInjected, GridMeterDailyCumulActiveEnergyWithdraw, GridMeterDailyCumulReactiveEnergyInjected, GridMeterDailyCumulReactiveEnergyWithdraw, OwnerMeterCommissioningCumulatedActiveEnergyInjected, OwnerMeterCommissioningCumulatedActiveEnergyWithdraw, OwnerMeterCommissioningCumulatedReactiveEnergyInjected, OwnerMeterCommissioningCumulatedReactiveEnergyWithdraw, OwnerMeterDailyCumulatedActiveEnergyInjected, OwnerMeterDailyCumulatedActiveEnergyWithdraw, OwnerMeterDailyCumulatedReactiveEnergyInjected, OwnerMeterDailyCumulatedReactiveEnergyWithdraw, OwnerMeterMonthlyCumulatedActiveEnergyInjected, OwnerMeterMonthlyCumulatedActiveEnergyWithdraw, OwnerMeterMonthlyCumulatedReactiveEnergyInjected, OwnerMeterMonthlyCumulatedReactiveEnergyWithdraw

**frequency** (4) : Frequency, OverfrequencyTrip, OwnerMeterFrequency, UnderfrequencyTrip

**other** (8) : ApparentPower, GridRtuWatchdog, MainCbProtectionRelayGteTooLong, OwnerMeterApparentPower, OwnerMeterPowerFactor, PowerFactor, TanPhi, Watchdog

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**status** (6) : EmergencyStopExt, EmergencyStopInt, LocalControlMode, LvRoomEmergencyStop, MvCircuitBreakerOpenedRemote, SpecialOperatingModeOn

**voltage** (14) : AcVoltageN, AcVoltageU12, AcVoltageU1N, AcVoltageU23, AcVoltageU2N, AcVoltageU31, AcVoltageU3N, OvervoltageTrip, OwnerMeterAcVoltageU12, OwnerMeterAcVoltageU23, OwnerMeterAcVoltageU31, UndervoltageTrip, VoltagePresence, ZeroSeqVoltageTrip

### PRT_MV_CIRCUIT_BREAKER (5 mesures)

**status** (4) : CircuitBreakerClosed, CircuitBreakerOpened, SwitchDisconnectorClosed, SwitchDisconnectorOpened

**unknown** (1) : CircuitBreakerResetCmd

### PRT_MV_SWITCHING_DEVICE_DISCONNECTOR (2 mesures)

**status** (2) : DisconnectorClosed, DisconnectorOpened

### PRT_MV_SWITCHING_DEVICE_DOUBLE_DISCONNECTOR (3 mesures)

**status** (3) : DisconnectorOpened, DoubleDisconnectorClosed, DoubleDisconnectorOpened

### PRT_MV_SWITCHING_DEVICE_FUSE (1 mesures)

**other** (1) : BlowFuse

### PRT_MV_SWITCHING_DEVICE_GROUND (2 mesures)

**status** (2) : EarthingSwitchClosed, EarthingSwitchOpened

### PRT_MV_SWITCHING_DEVICE_SWITCH (2 mesures)

**status** (2) : SwitchClosed, SwitchOpened

### PUMPING_GALERY (2 mesures)

**other** (2) : PumpingGalleryWaterLevel, PumpingWaterLevel

### PYRANOMETER (16 mesures)

**irradiance** (8) : DiffuseHorizontalIrradiance, DirectNormalIrradiance, HorizontalIrradiance, HorizontalIrradiance2, IrradianceExclusionActivated, ReflectedHorizontalIrradiance, ReflectedTiltedIrradiance, TiltedIrradiance

**other** (3) : AtmosphericPressure, Hygrometry, Rainfall

**temperature** (3) : AmbientTemperature, Temperature1, TemperatureL1

**wind_direction** (1) : WindDirection

**wind_speed** (1) : WindSpeed

### RACK (10 mesures)

**current** (1) : DcCurrent

**other** (2) : Humidity, InsulationResistance

**power_active** (1) : DcPower

**temperature** (3) : MaxCellTemperature, MinCellTemperature, Temperature

**voltage** (3) : DcVoltage, MaxCellVoltage, MinCellVoltage

### REMOTE_TERMINAL_UNIT (44 mesures)

**other** (9) : GridRtuConnectAuthorizationOn, GridRtuConnectWaitingAuthorizationOn, GridRtuConnectionAuthorizationGridRequest, GridRtuFarmConnectedToGrid, GridRtuFarmDisconnectedToGrid, GridRtuFarmUnavailableToGrid, GridRtuGridDisconnectOff, GridRtuGridDisconnectOn, GridRtuWatchdog

**power_active** (10) : ActivePowerLimitationActivated, ActivePowerLimitationSetpoint, ActivePowerLimitationSetpointGrid, ActivePowerSetpoint, GridRtuActivePowerLimitationCmd, GridRtuActivePowerLimitationEndCmd, GridRtuActivePowerLimitationOff, GridRtuActivePowerLimitationOn, GridRtuActivePowerLimitationReqFromGU, GridRtuActivePowerLimitationValue

**power_reactive** (10) : GridRtuReactivePowerLimitationCmd, GridRtuReactivePowerLimitationEndCmd, GridRtuReactivePowerLimitationOff, GridRtuReactivePowerLimitationOn, GridRtuReactivePowerLimitationReqFromGU, GridRtuReactivePowerLimitationValue, ReactivePowerLimitationActivated, ReactivePowerLimitationSetpoint, ReactivePowerLimitationSetpointGrid, ReactivePowerSetpoint

**status** (15) : EmergencyStopDisconnectionStartStatus, EmergencyStopDisconnectionStopStatus, FallbackModeActivated, GridRtuConnectAuthorizationCmd, GridRtuDisconnectionStartCmdGridRequest, GridRtuDisconnectionStopCmdGridRequest, GridRtuEmergencyDisconnectionStartCmd, GridRtuEmergencyDisconnectionStopCmd, GridRtuEmergencyStartCmdGridRequest, GridRtuEmergencyStopCmdGridRequest, GridRtuEmergencyStopDisconnectedToGrid, InverterStartCmd, InverterStopCmd, RemoteStartRequest, RemoteStopRequest

### SOLARFARM (29 mesures)

**irradiance** (2) : HorizontalIrradiance, TiltedIrradiance

**other** (13) : ApparentPower, CosPhi, EdgeLifeWord, InternalAvailability, InternalNbKOA, InternalNbKOC, InternalNbKOM, InternalNbOK, InternalNbOKD, InternalNbTotal, InverterCount, LifeWord, NbTotal

**power_active** (3) : ActivePower, ActivePowerLimitationSetpoint, ActivePowerLimitationValue

**power_reactive** (1) : ReactivePower

**status** (1) : SwitchDisconnectorClosingCmd

**temperature** (1) : ModuleTemperature

**unknown** (7) : AlarmSummary, Availability, NbKOA, NbKOC, NbKOM, NbOK, NbOKD

**wind_direction** (1) : WindDirection

### SPEED_LOAD_GOVERNOR (6 mesures)

**other** (6) : DerivationTime, DroopSpeedControl, IntegrationTime, LimitPosition, PidIntegrationGain, PidProportionalGain

### SPR_MEDIUM_VOLTAGE_FEEDER (13 mesures)

**current** (4) : AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN

**frequency** (1) : Frequency

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**voltage** (6) : AcVoltageU12, AcVoltageU1N, AcVoltageU23, AcVoltageU2N, AcVoltageU31, AcVoltageU3N

### SPR_MV_CIRCUIT_BREAKER (2 mesures)

**status** (2) : CircuitBreakerClosed, CircuitBreakerOpened

### SPR_MV_SWITCHING_DEVICE_DISCONNECTOR (2 mesures)

**status** (2) : DisconnectorClosed, DisconnectorOpened

### SPR_MV_SWITCHING_DEVICE_FUSE (1 mesures)

**other** (1) : BlowFuse

### SPR_MV_SWITCHING_DEVICE_GROUND (2 mesures)

**status** (2) : EarthingSwitchClosed, EarthingSwitchOpened

### STRING (11 mesures)

**current** (1) : DcCurrent

**power_active** (1) : DcPower

**unknown** (8) : DcCurrent1Dep, DcCurrent2Dep, DcCurrent3Dep, DcCurrent4Dep, DcCurrent5Dep, DcCurrent6Dep, DcCurrent7Dep, DcCurrent8Dep

**voltage** (1) : DcVoltage

### SUBSIDIARY (3 mesures)

**power_active** (3) : ActivePower, MarginCapacityActivePower, PowerPurchaseAgreementActivePower

### SUBSTATION (68 mesures)

**alarm** (2) : MainCbProtectionRelayTrip, MvRoomFireAlarm

**current** (3) : OwnerMeterAcCurrentI1, OwnerMeterAcCurrentI2, OwnerMeterAcCurrentI3

**energy** (1) : DailyCumulatedActiveEnergy

**frequency** (1) : OwnerMeterFrequency

**irradiance** (2) : HorizontalIrradiance, TiltedIrradiance

**other** (4) : BatteryChargeLevel, GridRtu, MvRoomIntrusion, OwnerMeterPowerFactor

**power_active** (5) : ActivePower, ActivePowerLimitationSetpoint, ActivePowerLimitationValue, DcPower, StatusGridRtuActivePowerLimitationReqFromGU

**power_reactive** (2) : ReactivePower, StatusGridRtuReactivePowerLimitationReqFromGU

**status** (16) : EmergencyStopDisconnectionStartStatus, StartCmd, StateOfChargeEnergy, StatusAux48vFaultSynthesis, StatusAux48vLowBattery, StatusEmergencyStop, StatusGridRtuConnectAuthorizationReqFromGU, StatusGridRtuConnectedToGrid, StatusGridRtuEmergencyErasingReqFromGU, StatusGridRtuGridDisconnectReqFromGU, StatusGridRtuPlantUnavailable, StatusGridRtuSpecialOperatingMode, StatusMainCbProtectionRelayC13_100Trip, StatusMainCbProtectionRelayGteTrip, StatusMvSgAuxFeedHvFuseBlow, StopCmd

**temperature** (2) : ModuleTemperature, Temperature 1

**unknown** (24) : HvSgMainCbCircuitBreakerClosed, HvSgMainCbCircuitBreakerOpened, HvSgMainCbCircuitBreakerTrip, MvSgAuxFeedCircuitBreakerClosed, MvSgAuxFeedCircuitBreakerOpened, MvSgAuxFeedCircuitBreakerTrip, MvSgGridCircuitBreakerClosed, MvSgGridCircuitBreakerOpened, MvSgGridCircuitBreakerTrip, MvSgGroundTransformerCircuitBreakerClosed, MvSgGroundTransformerCircuitBreakerOpened, MvSgGroundTransformerCircuitBreakerTrip, OwnerMeterActivePower, OwnerMeterActivePowerInjected, OwnerMeterActivePowerWithdraw, OwnerMeterReactivePower, OwnerMeterReactivePowerInjected, OwnerMeterReactivePowerWithdraw, StatusGridRtuSwitch, StatusMainCbProtectionRelayTrip, StatusMvRoomFireAlarm, StatusMvRoomIntrusion, StatusMvSgMainCbCircuitBreakerLocalMode, StatusVoltPres

**voltage** (4) : OwnerMeterAcVoltageU12, OwnerMeterAcVoltageU23, OwnerMeterAcVoltageU31, StatusAux48vVoltagePresence

**wind_direction** (1) : WindDirection

**wind_speed** (1) : WindSpeed

### SUBSTATION_ELECTRICAL_METER (19 mesures)

**current** (3) : AcCurrentI1, AcCurrentI2, AcCurrentI3

**energy** (4) : ConsumedActiveEnergy10Minutes, DemandedReactiveEnergy10Minutes, NetProducedActiveEnergy10Minutes, SuppliedReactiveEnergy10Minutes

**frequency** (1) : GridFrequency

**other** (2) : ApparentPower, CosPhi

**power_active** (2) : ActivePower, ActivePowerSetpoint

**power_reactive** (1) : ReactivePower

**voltage** (6) : AcVoltageU12, AcVoltageU23, AcVoltageU31, AcVoltageV1, AcVoltageV2, AcVoltageV3

### SUBSTATION_GENERATOR (3 mesures)

**energy** (2) : CommissioningCumulatedActiveEnergy, DailyCumulatedActiveEnergy

**other** (1) : CosPhi

### SUCTION_HEAD_RACE (1 mesures)

**other** (1) : PumpingWaterLevel

### SURGE_TANK (6 mesures)

**other** (6) : SurgeTankPressure, SurgeTankWaterLevel, SurgeTankWaterLevelCorrection, TheoreticalWaterLevel, WaterLevel, Waterflow

### TAILRACE (3 mesures)

**other** (3) : SpillwayWaterLevel, SpillwayWaterflow, WaterLevel

### TRACKER (17 mesures)

**alarm** (1) : TrackerAlert

**angle** (2) : TrackerAngle, TrackerSetpointAngle

**current** (2) : CurrentMotor, TrackerMotorCurrent

**irradiance** (5) : HorizontalIrradiance, RefCellIrradiance, RefCellIrradiance2, TiltedIrradiance, TiltedIrradiance2

**other** (3) : BatteryChargeLevel, LastUpdateTime, TrackerMode

**status** (1) : TrackerStatus

**unknown** (1) : TrackerMotorAlarm

**voltage** (2) : BatteryVoltage, BatteryVoltage?

### TRACKER_CONTROLLER (2 mesures)

**other** (1) : SnowHeight

**wind_speed** (1) : WindSpeed

### TRANSFORMER (26 mesures)

**alarm** (6) : GasPressureTemperatureRelayGasStop, GasPressureTemperatureRelayGasWarning, GasPressureTemperatureRelayTemperatureStop, GasPressureTemperatureRelayTemperatureWarning, TransformerGasPressureTemperatureAlarm, TransformerOverTemperatureAlarm

**current** (3) : AcCurrentI1, AcCurrentI2, AcCurrentI3

**frequency** (1) : GridFrequency

**status** (1) : EarthingSwitchOpened

**temperature** (8) : MvWindingTemperatureAlarm, TransformerOilTemperature, TransformerTemperature1, TransformerTemperature2, TransformerTemperature3, TransformerTemperaturePhase1, TransformerTemperaturePhase2, TransformerTemperaturePhase3

**voltage** (7) : AcVoltageU12, AcVoltageU1N, AcVoltageU23, AcVoltageU31, AcVoltageV1, AcVoltageV2, AcVoltageV3

### TRANSMISSION_LINE (2 mesures)

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

### TRS_EHV_CIRCUIT_BREAKER (2 mesures)

**status** (2) : CircuitBreakerClosed, CircuitBreakerOpened

### TRS_EXTRA_HIGH_VOLTAGE_FEEDER (14 mesures)

**current** (4) : AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN

**frequency** (1) : Frequency

**other** (1) : ApparentPower

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**voltage** (6) : AcVoltageU12, AcVoltageU1N, AcVoltageU23, AcVoltageU2N, AcVoltageU31, AcVoltageU3N

### TRS_HIGH_VOLTAGE_FEEDER (21 mesures)

**current** (4) : AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN

**energy** (1) : DailyCumulatedActiveEnergy

**frequency** (1) : Frequency

**other** (2) : ApparentPower, CosPhi

**power_active** (3) : ActivePower, ConsumedActivePower, ProducedActivePower

**power_reactive** (1) : ReactivePower

**status** (3) : LocalControlMode, RemoteControlMode, SwitchClosed

**voltage** (6) : AcVoltageU12, AcVoltageU1N, AcVoltageU23, AcVoltageU2N, AcVoltageU31, AcVoltageU3N

### TRS_HV_CIRCUIT_BREAKER (2 mesures)

**status** (2) : CircuitBreakerClosed, CircuitBreakerOpened

### TRS_HV_SWITCHING_DEVICE_DISCONNECTOR (2 mesures)

**status** (2) : DisconnectorClosed, DisconnectorOpened

### TRS_HV_SWITCHING_DEVICE_FUSE (1 mesures)

**other** (1) : BlowFuse

### TRS_HV_SWITCHING_DEVICE_GROUND (2 mesures)

**status** (2) : EarthingSwitchClosed, EarthingSwitchOpened

### TRS_MEDIUM_VOLTAGE_FEEDER (21 mesures)

**current** (4) : AcCurrentI1, AcCurrentI2, AcCurrentI3, AcCurrentN

**frequency** (1) : Frequency

**other** (2) : ApparentPower, CosPhi

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**status** (4) : LocalControlMode, RemoteControlMode, SwitchClosed, SwitchOpened

**temperature** (2) : TransformerOilTemperature, TransformerWindingTemperature

**voltage** (6) : AcVoltageU12, AcVoltageU1N, AcVoltageU23, AcVoltageU2N, AcVoltageU31, AcVoltageU3N

### TRS_MV_CIRCUIT_BREAKER (2 mesures)

**status** (2) : CircuitBreakerClosed, CircuitBreakerOpened

### TRS_MV_SWITCHING_DEVICE_DISCONNECTOR (2 mesures)

**status** (2) : DisconnectorClosed, DisconnectorOpened

### TRS_MV_SWITCHING_DEVICE_FUSE (1 mesures)

**other** (1) : BlowFuse

### TRS_MV_SWITCHING_DEVICE_GROUND (2 mesures)

**status** (2) : EarthingSwitchClosed, EarthingSwitchOpened

### TURBINE (38 mesures)

**other** (23) : LimitPosition, OpeningSetpoint, ServoMotor1Position, ServoMotor2Position, ServoMotor3Position, ServoMotor4Position, ServoMotor5Position, ServoMotor6Position, ShaftSealFlowPressure, ShaftSealFlowWaterflow, UpperRunnerBandPressure, VibrationsPositionAbsolutAxialDisplacement, VibrationsPositionAxialDisplacementX, VibrationsPositionAxialDisplacementY, VibrationsPositionGapAxialDisplacement, VibrationsPositionRadialTurbine, VibrationsSpeedAxialThrustBearingTurbine, VibrationsSpeedAxialTurbineBearing, VibrationsSpeedRadialThrustBearingTurbine, VibrationsSpeedRadialTurbineBearing, VibrationsSpeedRadialUpperGeneratorBearing, WicketGateMeasuredPosition, WicketGatePosition

**temperature** (15) : BearingShellTemperatureTurbine, CounterThrustBearingTemperatureTurbine, GreasingOilTemperature, OilTemperatureTurbine, PlainBearingOilTemperature, PlainBearingShellTemperature1, PlainBearingShellTemperature2, ShaftSealTemperatureTurbine, ThrustBearingOilTemperature, ThrustBearingShellTemperature, ThrustBearingShellTemperature1, ThrustBearingShellTemperature2, ThrustBearingTemperatureTurbine, TurbineBearingShellTemperatureGeneratorSide, TurbineBearingShellTemperatureTurbineSide

### UNINTERRUPTIBLE_POWER_SUPPLY (11 mesures)

**alarm** (2) : Alarms.Alm_DefCom, Ups48VdcGeneralAlarm

**other** (1) : Ups48VdcLowBattery

**status** (3) : CircuitBreakerClosed, CircuitBreakerOpened, Ups48VdcRunningOnBattery

**unknown** (1) : Ups230VacRunningOnBattery

**voltage** (4) : 48VdcVoltageAbsence, Ups230VacVoltagePresence, Ups48VdcVoltagePresence, VoltagePresence

### UNIT (5 mesures)

**other** (2) : PumpingWaterflow, Waterflow

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**status** (1) : OperationState

### UNIT_GENERATOR (11 mesures)

**frequency** (2) : Frequency, FrequencySetpoint

**other** (1) : Waterflow

**power_active** (6) : ActivePower, ActivePowerSetpoint, OptimumActivePower1, OptimumActivePower2, OptimumActivePower3, RealLoadActivePowerSetpoint

**power_reactive** (2) : ReactivePower, ReactivePowerSetpoint

### UNIT_PENSTOCK (3 mesures)

**other** (3) : PenstockPressure, PenstockWaterflow, WaterflowCorrectedForHead

### UNIT_PUMP (1 mesures)

**power_active** (1) : ActivePower

### UPSTREAM_PLANT (1 mesures)

**other** (1) : Waterflow

### UPSTREAM_PLANT_GENERATOR (1 mesures)

**power_active** (1) : ActivePower

### UPSTREAM_PLANT_WATER_INTAKE_VALVE (2 mesures)

**other** (2) : GatePositionWaterIntake, Waterflow

### VENTILATION_AIR_CONDITIONNING (2 mesures)

**temperature** (2) : LvRoomTemperature, MvRoomTemperature

### WATER_INTAKE (8 mesures)

**other** (8) : FilterReservoirJunctionWaterLevel, OptimumWaterflow, ReservoirJunctionWaterLevel, UpstreamReservoirWaterIntakeWaterLevel, UpstreamWaterIntakeWaterflow, WaterLevel, Waterflow, WaterflowLimitation

### WATER_INTAKE_CHANNEL (3 mesures)

**other** (3) : ChannelWaterflow, GatePositionWaterIntakeChannel, WaterLevel

### WATER_INTAKE_DESANDER (12 mesures)

**other** (12) : DesanderChannelWaterflow, DesanderTransferableWaterflow, NumberValvesToOpenGateSetpoint, Par1V6Waterflow, Par2V6Waterflow, Par3V6Waterflow, Par4V6Waterflow, Par5V6Waterflow, Par6V6Waterflow, Par7V6Waterflow, SpillOutWaterflow, WaterLevel

### WATER_INTAKE_PIT (2 mesures)

**other** (2) : SpillOutWaterLevel, Waterflow

### WATER_INTAKE_TARP (1 mesures)

**other** (1) : SpillOutWaterflow

### WATER_INTAKE_VALVE (2 mesures)

**other** (2) : GatePositionWaterIntake, Waterflow

### WEATHER_STATION (44 mesures)

**alarm** (1) : Alarms.Alm_DefCom

**current** (3) : AcCurrentI1, AcCurrentI2, AcCurrentI3

**frequency** (1) : Frequency

**irradiance** (12) : DiffuseHorizontalIrradiance, DirectNormalIrradiance, HorizontalIrradiance, HorizontalIrradiance2, RefCellIrradiance, RefCellIrradiance2, ReflectedHorizontalIrradiance, ReflectedTiltedIrradiance, TiltedIrradiance, TiltedIrradiance1Avg, TiltedIrradiance2, TiltedIrradiance2Avg

**other** (9) : AtmosphericPressure, BatteryChargeLevel, CosPhi, DailyRainfall, HourlyRainfall, Humidity, Hygrometry, Rainfall, UpsBatteryChargeLevel

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**temperature** (11) : AmbientTemperature, AmbientTemperature2, AmbientTemperatureAvg1, AmbientTemperatureAvg2, DewTemperature, ModuleTemperature, ModuleTemperatureAvg1, ModuleTemperatureAvg2, ModuleTemperatureAvg3, Temperature1, Temperature2

**voltage** (3) : AcVoltageU12, AcVoltageU23, AcVoltageU31

**wind_direction** (1) : WindDirection

**wind_speed** (1) : WindSpeed

### WINDFARM (29 mesures)

**other** (16) : CountElectrical, CountFire, CountIce, CountIntrusion, CountReset, CountUnderperform, InternalAvailability, InternalNbKOA, InternalNbKOC, InternalNbKOM, InternalNbOK, InternalNbOKD, InternalNbTotal, InverterCount, LifeWord, NbTotal

**power_active** (1) : ActivePower

**power_reactive** (1) : ReactivePower

**unknown** (9) : AlarmSummary, Availability, NbEolienne, NbKOA, NbKOC, NbKOM, NbOK, NbOKD, WindTurbineCount

**wind_direction** (1) : WindDirection

**wind_speed** (1) : WindSpeed

### WIND_TURBINE (282 mesures)

**alarm** (3) : ActiveAlarm, AlarmIntrusion, AlarmSummary_LastAlarmDetail

**angle** (24) : NacelleAngle, PitchAngleBlade, PitchAngleBlade1, PitchAngleBlade2, PitchAngleBlade3, PitchAngleRedundantBlade1, PitchAngleRedundantBlade2, PitchAngleRedundantBlade3, PitchAngleSetpoint, PitchBlockMainfoldOilPressureBlade1, PitchBlockMainfoldOilPressureBlade2, PitchBlockMainfoldOilPressureBlade3, PitchCylinderPressure1, PitchCylinderPressure2, PitchCylinderPressure3, SetpointPitchAxis1, SetpointPitchAxis11s, SetpointPitchAxis2, SetpointPitchAxis21s, SetpointPitchAxis3, SetpointPitchAxis31s, YawEngagementTime, YawEngagementTimeCCW, YawEngagementTimeCW

**current** (14) : AcCurrentI1, AcCurrentI2, AcCurrentI3, Current1s, DcCurrentInverter, LvGridCurrentPhase1, LvGridCurrentPhase2, LvGridCurrentPhase3, LvRotorCurrentPhase1, LvRotorCurrentPhase2, LvRotorCurrentPhase3, RotorCurrentElectricalPitchMotor1, RotorCurrentElectricalPitchMotor2, RotorCurrentElectricalPitchMotor3

**energy** (29) : ConnectedProducedActiveEnergyDelta10Minutes, ConnectedProducedActiveEnergyDeltaCumulative, ConnectedProducedActiveEnergyStar10Minutes, ConnectedProducedActiveEnergyStarCumulative, ConnectedSuppliedReactiveEnergyDelta10Minutes, ConnectedSuppliedReactiveEnergyDeltaCumulative, ConnectedSuppliedReactiveEnergyStar10Minutes, ConnectedSuppliedReactiveEnergyStarCumulative, ConsumedActiveEnergy10Minutes, ConsumedActiveEnergyCumulative, DemandedReactiveEnergy10Minutes, DemandedReactiveEnergyCumulative, DisconnectedProducedActiveEnergy10Minutes, DisconnectedProducedActiveEnergyCumulative, DisconnectedSuppliedReactiveEnergy10Minutes, DisconnectedSuppliedReactiveEnergyCumulative, GeneratorFan1CounterRuntime, GeneratorFan2CounterRuntime, NetProducedActiveEnergy10Minutes, NetProducedActiveEnergyCumulative, NetSuppliedReactiveEnergy10Minutes, NetSuppliedReactiveEnergyCumulative, OpTimeCounterForGridOk, ProducedActiveEnergy10Minutes, ProducedActiveEnergyCumulative, SuppliedActiveEnergyCumulative, SuppliedReactiveEnergy10Minutes, SuppliedReactiveEnergyCumulative, TotalTimeCounter

**frequency** (2) : Frequency, GridFrequency

**irradiance** (1) : HorizontalIrradiance

**other** (60) : ApparentPower, AtmosphericPressure, AvailabilitySinceCommissioningDate, BrakeAccumulatorPressure, BrakePressure, CableWinding, ControllerVersion, ConverterCalculatedTorque, ConverterTorque, ConverterTorqueSetpoint, CosPhi, CosPhiSetpoint, CurtailmentSummary, DriveTrainOscillationZ, FlashLightType, GearAfterInlineFilterPressure, GearAfterOfflineFilterPressure, GearBeforeInlineFilterPressure, GearCoolantLevel, GearCoolantPumpPressure, GearCoolantTankPressure, GearGravityTankOilPressure, GearMainTankOilPressure, GearboxOilInletPressure, GearboxOilPumpPressure, GearboxRotationSpeed, GeneratorCoolantLevel, GeneratorCoolantPumpPressure, GeneratorCoolantTankPressure, GeneratorRotationSpeed, GeneratorRpmSetpoint, GeneratorRpmSetpoint1s, GridOperationTime, GridOperationTimeCumulative, Humidity, HydraulicPressure, InternalGridOperationTime1, InternalGridOperationTime2, KOC, LoadBlade1, LoadBlade2, LoadBlade3, NacelleHumidity, OemAvailabilityTimeBased, OilParticleCountSinceLastReset, PowerCableLoad, Rainfall, RelativeVanePosition, RelativeVanePosition1, RelativeVanePosition2, RotorRotationSpeed, TowerAccelerationXDirection, TowerAccelerationXDirection1P, TowerAccelerationXDirection3P, TowerAccelerationYDirection, TowerAccelerationYDirection1P, TowerAccelerationYDirection3P, TowerOscillX1s, TowerOscillationX, TowerOscillationY

**power_active** (6) : ActivePower, ActivePowerLimitationActivated, ActivePowerLimitationSetpoint, ActivePowerSetPoint, ActivePowerSetpoint, TheoreticalActivePower

**power_reactive** (5) : ReactivePower, ReactivePowerLimitationActivated, ReactivePowerLimitationSetpoint, ReactivePowerSetPoint, ReactivePowerSetpoint

**status** (16) : ActiveStatusCodes, ActiveStatusCommandControlValue, ActiveStatusStatusValue, ActiveStatusValue, AlarmSummary_LastStopDate, DropShadowStop, EarthingSwitchOpened, FireDetectionStatus, FlashLightStatus, FlashLightStatus1, IceDetectionStatus, InternalStatus, IntrusionStatus, MismatchStatus, Status, YawStatus

**temperature** (74) : AmbientTemperature, BearingGearTemperature, BearingGearTemperature1, Converter1HeatSinkTemperature, Converter2HeatSinkTemperature, ConverterAirTemperature, ConverterCoolantTemperature, CpuTemperature, ExcitationHeatSinkTemperature, GearBearingHollowShaftGenerator1Temperature, GearBearingHollowShaftRotorTemperature, GearCoolantTemperature, GearOilTemperature, GearboxHousingTemperature, GearboxOilInletTemperature, GearboxTemperature, GeneratorBearingDeTemperature, GeneratorBearingNdeTemperature, GeneratorCoolantInletTemperature, GeneratorCoolantOutletTemperature, GeneratorL1Temperature, GeneratorL2Temperature, GeneratorRotorTemperature, GeneratorRotorTemperature2, GeneratorSlipRingTemperature, GeneratorStatorTemperature, GeneratorWindingL1Temperature, GeneratorWindingL2Temperature, GeneratorWindingL3Temperature, GeneratorWindingTemperatureSegment1, GeneratorWindingTemperatureSegment2, GeneratorWindingTemperatureSegment3, GeneratorWindingTemperatureSegment4, GeneratorWindingTemperatureSegment5, GeneratorWindingTemperatureSegment6, GridBusbarTemperature, GridConverterPhase1Temperature, HssGearBearingGenSideTemperature, HssGearBearingGenSideTemperature2, HssGearBearingRotSideTemperature, HubTemperature, HydraulicOilTemperature, HydraulicPitchOilTemperature, ImsGearBearingGenSideTemperature, ImsGearBearingRotSideTemperature, MainBearingTemperatureNonRotorEnd, MainBearingTemperatureRotorEnd, MainReactorUTemperature, MainReactorVTemperature, MainReactorWTemperature, NacelleTemperature, OutsideTemperature, PitchHeatSinkTemperatureBlade1, PitchHeatSinkTemperatureBlade2, PitchHeatSinkTemperatureBlade3, TemperatureBlade1, TemperatureBlade2, TemperatureBlade3, TemperatureElectricPitchMotor1, TemperatureElectricPitchMotor2, TemperatureElectricPitchMotor3, TopBoxTemperature, TowerBaseBoxTemperature, TowerTemperature, TransformerCineTemperaturePhase1, TransformerCineTemperaturePhase2, TransformerCineTemperaturePhase3, TransformerOilTemperature, TransformerRoomTemperature, TransformerTemperature, TransformerTemperaturePhase1, TransformerTemperaturePhase2, TransformerTemperaturePhase3, YawMotorTemperature

**unknown** (28) : AcGridVoltageV1, AcGridVoltageV2, AcGridVoltageV3, AlarmSummary, AlarmSummary.LastAlarmDetail, AlarmSummary.LastStopDate, AlarmSummary.Status, BoxTopAlertFireTurbineWind, CommandReset, CommandReseted, CommandStart, CommandStarted, CommandStop, CommandStopped, DisconnectStatus, ElectricalStatus, FireStatus, HydraulicOilPressure, ImsGearBearingRotorSideTemperature, ResetStatus, SetpointPitch, StatusCode, SysOpStateInt, TowerOscillY1s, TurbineEstado, UnderperformStatus, WindTurbineFireAlertAmbientTemp, WindTurbineFireAlertGearOilTemp

**voltage** (10) : AcVoltageU12, AcVoltageU23, AcVoltageU31, AcVoltageV1, AcVoltageV2, AcVoltageV3, EffGridVoltage, LvGridVoltagePhase1, LvGridVoltagePhase2, LvGridVoltagePhase3

**wind_direction** (4) : WindDirection, WindDirection1, WindDirection10s, WindDirection2

**wind_speed** (6) : WindSpeed, WindSpeed1TurbulenceIntensity, WindSpeed2TurbulenceIntensity, WindSpeedAnemometer1, WindSpeedAnemometer2, WindSpeedTurbulenceIntensity

### null (4 mesures)

**other** (3) : DoorOpen, HVACActivated, Humidity

**temperature** (1) : Temperature

## 4. Familles de mesures

| Famille | Nb | Exemples |
|---|---|---|
| other | 140 | Aux24vFaultSynthesis, Aux48vFaultSynthesis, AuxFaultSynthesis, AuxMainCbFaultSynthesis, BypassFailure... |
| temperature | 99 | AcInletTemperature, AcModuleCabinTemperature, AmbientTemperature, AmbientTemperature2, AmbientTemperatureAvg1... |
| power | 91 | ActivePower, ActivePowerLimit, ActivePowerLimitOn, ActivePowerLimitationActivated, ActivePowerLimitationAutoModeActivated... |
| status | 66 | AckFaultsStatus, ActiveStatusCodes, ActiveStatusCommandControlValue, ActiveStatusStatusValue, ActiveStatusValue... |
| voltage | 56 | 230VacVoltageAbsence, 48VdcVoltageAbsence, AcVoltage31, AcVoltageU12, AcVoltageU12LimitationSetpointGrid... |
| current | 37 | AcCurrentAvg, AcCurrentI1, AcCurrentI1Pwb1, AcCurrentI1Pwb2, AcCurrentI1Pwb3... |
| switching | 24 | AcSwitchDisconnectorOpened, AuxLvAcCircuitBreakerOpened, AuxMainCbCircuitBreakerOpened, BlowFuse, CircuitBreakerClosed... |
| command | 22 | CircuitBreakerClosingCmd, CircuitBreakerOpeningCmd, Control.StartCmd, Control.StopCmd, CosPhiLimitationSetpointGrid... |
| alarm | 20 | ActiveAlarm, AlarmSummary_LastAlarmDetail, AlarmSummary_LastStopDate, Alarms.Alm_DefCom, Alarms.wCodeDef... |
| energy | 20 | CommissioningCummulatedActiveEnergy, CommissioningCumulatedActiveEnergy, ConsumedActiveEnergyCumulative, DailyCumulatedActiveEnergy, DemandedReactiveEnergyCumulative... |
| irradiance | 13 | DiffuseHorizontalIrradiance, DirectNormalIrradiance, HorizontalIrradiance, HorizontalIrradiance2, IrradianceExclusionActivated... |
| pressure | 9 | AtmosphericPressure, GearboxOilInletPressure, HydraulicPressure, PitchCylinderPressure1, PitchCylinderPressure2... |
| battery | 7 | Aux24vRunningOnBattery, Aux48vLowBattery, Aux48vRunningOnBattery, BypassBattery, Ups1LowBattery... |
| power_factor | 6 | AuxCosPhi, CosPhi, CosPhiPwb1, CosPhiPwb2, CosPhiPwb3... |
| frequency | 6 | AuxFrequency, Frequency, FrequencySetpoint, GridFrequency, OverfrequencyTrip... |
| wind | 6 | CableWinding, WindDirection, WindDirection10s, WindSpeed, WindSpeedAnemometer1... |
| pitch | 6 | PitchAngleBlade1, PitchAngleBlade2, PitchAngleBlade3, SetpointPitchAxis11s, SetpointPitchAxis21s... |
| level | 5 | BatteryChargeLevel, FillingLevel, GearCoolantLevel, GeneratorCoolantLevel, WaterLevel |
| speed | 4 | FanSpeedLevel, GeneratorRotationSpeed, GeneratorRpmSetpoint1s, RotorRotationSpeed |
| counter | 4 | GeneratorFan1CounterRuntime, GeneratorFan2CounterRuntime, OpTimeCounterForGridOk, TotalTimeCounter |
| availability | 3 | AvailabilitySinceCommissioningDate, GridRtuFarmUnavailableToGrid, InternalAvailability |
| humidity | 2 | CabinHumidity, Humidity |
| torque | 2 | ConverterCalculatedTorque, ConverterTorqueSetpoint |
| angle | 2 | NacelleAngle, TrackerAngle |
| curtailment | 1 | CurtailmentSummary |
| oil | 1 | TransformerOilLevelError |
| yaw | 1 | YawStatus |

## 5. Synonymes (24 paires)

| Alias (typo/variante) | Nom canonique | Raison |
|---|---|---|
| CommissioningCummulatedActiveEnergy | CommissioningCumulatedActiveEnergy | typo: 'Cummulated' vs 'Cumulated' (double-m) |
| EarthingSwitchOpen | EarthingSwitchOpened | trailing 'ed': Open vs Opened |
| ImsGearBearingRotorSideTemperature | ImsGearBearingRotSideTemperature | abbreviation: 'Rot' vs 'Rotor' |
| OperatingState | OperationState | variant: 'Operating' vs 'Operation' |
| ModuleWorkState | OperationState | variant: 'Operating' vs 'Operation' |
| InverterWarning | InverterWarn | abbreviation: 'Warn' vs 'Warning' |
| InverterInvStatus | InverterStatus | redundant prefix: 'InverterInvStatus' vs 'InverterStatus' |
| InverterInvMode | InverterMode | redundant prefix: 'InverterInvMode' vs 'InverterMode' |
| GasPressureTemperatureRelayGasStop | TransformerGasPressureTemperatureAlarm | same DGPT2 relay alarm, different naming convention |
| MvVacVoltageAbsence | VoltagePresence | same HTA voltage monitoring, Presence/Absence annotation inconsistency |
| MvVacVoltagePresence | VoltagePresence | same HTA voltage monitoring, Presence/Absence annotation inconsistency |
| 230VacVoltageAbsence | Ups230VacVoltagePresence | same 230V AC voltage monitoring, generic VoltagePresence also acceptable |
| Ups230VacVoltageAbsence | Ups230VacVoltagePresence | same 230V AC voltage monitoring, generic VoltagePresence also acceptable |
| VoltagePresence | Ups230VacVoltagePresence | same 230V AC voltage monitoring, generic VoltagePresence also acceptable |
| 48VdcVoltageAbsence | Ups48VdcVoltagePresence | same 48V DC voltage monitoring, generic VoltagePresence also acceptable |
| Ups48VdcVoltageAbsence | Ups48VdcVoltagePresence | same 48V DC voltage monitoring, generic VoltagePresence also acceptable |
| VoltagePresence | Ups48VdcVoltagePresence | same 48V DC voltage monitoring, generic VoltagePresence also acceptable |
| InsulationMonitoringDeviceWarning | InsulationFault | same CPI insulation monitoring, Fault vs Warning granularity |
| LocalControlActivated | LocalControlMode | same local control state, Mode vs Activated naming |
| MvWindingTemperatureAlarm | TransformerOverTemperatureAlarm | same transformer temperature alarm, different specificity level |
| ActivePowerLimitationSetpointRemoteCentreCmd | ActivePowerLimitationSetpointRemoteCentre | same setpoint, with/without Cmd suffix |
| Control.StopCmd | InverterStopCmd | same stop command, Inverter prefix vs Control prefix |
| Control.StartCmd | InverterStartCmd | same start command, Inverter prefix vs Control prefix |
| ExternalEmergencyStop | ExternalLvRoomEmergencyStop | same external emergency stop, with/without LvRoom specificity |
| EmergencyStopExt | ExternalLvRoomEmergencyStop | same external emergency stop, with/without LvRoom specificity |
| LocalControlActivated | LocalControlMode | same local control state, different naming. NOTE: SwitchDisconnectorLocalMode excluded — specific to disconnector equipment. |
| LocalModeStatus | LocalControlMode | same local control state, different naming. NOTE: SwitchDisconnectorLocalMode excluded — specific to disconnector equipment. |
| AuxMainCbCircuitBreakerOpened | CircuitBreakerOpened | same CB opened, with/without AuxMainCb prefix |
| Aux48vFaultSynthesis | Ups48VdcGeneralAlarm | same 48V fault/alarm, Aux vs Ups naming |
| SwitchDisconnectorOpened | DisconnectorOpened | same disconnector opened state, different naming. NOTE: EarthingSwitchOpen is NOT included — different equipment (safety grounding vs generic disconnector). SwitchOpened also excluded — too generic. |
| DoubleDisconnectorOpened | DisconnectorOpened | same disconnector opened state, different naming. NOTE: EarthingSwitchOpen is NOT included — different equipment (safety grounding vs generic disconnector). SwitchOpened also excluded — too generic. |
| Aux48vRunningOnBattery | Ups48VdcRunningOnBattery | same 48V battery status, Aux vs Ups prefix |
| MvNetworkPresence | MvVacVoltageAbsence | same MV voltage monitoring, Presence/Absence/Network variants |
| VoltagePresence | MvVacVoltageAbsence | same MV voltage monitoring, Presence/Absence/Network variants |
| MvVacVoltagePresence | MvVacVoltageAbsence | same MV voltage monitoring, Presence/Absence/Network variants |
| LvSwitchboardOverTemperatureAlarm | ElectricalCabinetTemperatureAlarm | same LV cabinet temperature alarm, different naming |
| AuxEthernetSwitch1Alarm | WatchdogEthernetSwitch | same ethernet switch watchdog/alarm |
| CommunicationStatus | KOC | v5d: CommunicationStatus -> KOC (canonical name in Darwin) |
| SwitchDisconnectorClosedMemory | SwitchDisconnectorClosed | v5d: Memory variant is same state |
| SunPositionAngle | TrackerSetpointAngle | v5d: SunPositionAngle is tracker setpoint expressed differently |
| LastAcquisitionDate | LastUpdateTime | v5d: LastAcquisitionDate -> LastUpdateTime (same concept) |
| DcStringCurrent | DcCurrent | v5d: DcStringCurrent -> DcCurrent (string-level DC current) |
| StatusStopStatus | StopStatus | v5d: StatusStopStatus -> StopStatus (redundant Status prefix) |
| PowerFactor | CosPhi | v5d: PowerFactor -> CosPhi (same electrical measurement) |