-- phpMyAdmin SQL Dump
-- version 5.2.2
-- https://www.phpmyadmin.net/
--
-- Hôte : localhost
-- Généré le : jeu. 19 nov. 2026 à 11:24
-- Version du serveur : 10.11.14-MariaDB-0+deb12u2
-- Version de PHP : 8.3.31

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Base de données : `e2202507`
--

-- --------------------------------------------------------

--
-- Structure de la table `activite`
--

CREATE TABLE `activite` (
  `IDAct` int(11) NOT NULL,
  `Titre` varchar(120) NOT NULL DEFAULT '',
  `TypeAct` tinyint(4) NOT NULL DEFAULT 0,
  `IDCat` int(11) DEFAULT NULL
) ENGINE=MyISAM DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;

-- --------------------------------------------------------

--
-- Structure de la table `categorie`
--

CREATE TABLE `categorie` (
  `IDCat` mediumint(9) NOT NULL,
  `Titre` varchar(120) NOT NULL DEFAULT ''
) ENGINE=MyISAM DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;

-- --------------------------------------------------------

--
-- Structure de la table `transition`
--

CREATE TABLE `transition` (
  `IDTran` bigint(20) NOT NULL,
  `Utilisateur` varchar(70) NOT NULL DEFAULT '',
  `Titre` varchar(120) NOT NULL DEFAULT '',
  `Attribut` varchar(200) DEFAULT NULL,
  `Date` date NOT NULL DEFAULT '0000-00-00',
  `Heure` time NOT NULL DEFAULT '00:00:00',
  `Delai` time DEFAULT NULL,
  `RefTran` bigint(20) DEFAULT 0,
  `Commentaire` varchar(100) DEFAULT NULL
) ENGINE=MyISAM DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;

-- --------------------------------------------------------

--
-- Structure de la table `typeu`
--

CREATE TABLE `typeu` (
  `IDTypeU` smallint(6) NOT NULL,
  `Titre` varchar(70) NOT NULL DEFAULT ''
) ENGINE=MyISAM DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci COMMENT='Contient les informations de différents types d''utilisateur';

-- --------------------------------------------------------

--
-- Structure de la table `userfiles`
--

CREATE TABLE `userfiles` (
  `ID` bigint(20) NOT NULL,
  `User` varchar(70) NOT NULL,
  `IDForum` bigint(20) DEFAULT NULL,
  `IDMsg` bigint(20) NOT NULL,
  `Filenameo` varchar(70) NOT NULL,
  `Filenamer` varchar(20) NOT NULL,
  `Filetype` varchar(5) DEFAULT NULL,
  `Filesize` varchar(12) DEFAULT NULL,
  `Dateupload` date NOT NULL DEFAULT '0000-00-00',
  `Timeupload` time NOT NULL DEFAULT '00:00:00',
  `Date_la` date DEFAULT '0000-00-00',
  `Time_la` time DEFAULT '00:00:00',
  `Nbdownload` bigint(20) DEFAULT 0,
  `Filestatus` tinyint(4) DEFAULT 0
) ENGINE=MyISAM DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;

-- --------------------------------------------------------

--
-- Structure de la table `usertool`
--

CREATE TABLE `usertool` (
  `IDUser` int(11) NOT NULL,
  `Name` varchar(20) NOT NULL DEFAULT '',
  `Surname` varchar(20) NOT NULL DEFAULT '',
  `Email` varchar(50) DEFAULT NULL,
  `Login` varchar(20) NOT NULL DEFAULT '',
  `Password` varchar(20) NOT NULL DEFAULT '',
  `Type` varchar(20) NOT NULL DEFAULT '',
  `Comment` varchar(50) DEFAULT NULL
) ENGINE=MyISAM DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;

-- --------------------------------------------------------

--
-- Structure de la table `usertool_notes`
--

CREATE TABLE `usertool_notes` (
  `IDNote` int(11) NOT NULL,
  `Username` varchar(20) NOT NULL DEFAULT '',
  `Share` tinyint(4) NOT NULL DEFAULT 0,
  `Nbmax` tinyint(4) NOT NULL DEFAULT 0,
  `Note` text DEFAULT NULL,
  `Date` date NOT NULL DEFAULT '0000-00-00',
  `Lastaccess` date NOT NULL DEFAULT '0000-00-00'
) ENGINE=MyISAM DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;

-- --------------------------------------------------------

--
-- Structure de la table `usertool_param`
--

CREATE TABLE `usertool_param` (
  `IDParam` int(11) NOT NULL,
  `Paramname1` varchar(30) DEFAULT 'sortout',
  `Paramvalue1` varchar(5) DEFAULT 'DESC',
  `Description1` varchar(50) DEFAULT NULL,
  `Paramname2` varchar(30) DEFAULT 'colour',
  `Paramvalue2` varchar(5) DEFAULT '1',
  `Description2` varchar(50) DEFAULT NULL,
  `Paramname3` varchar(30) DEFAULT 'timeinterval',
  `Paramvalue3` varchar(5) DEFAULT '8',
  `Description3` varchar(50) DEFAULT NULL,
  `Paramname4` varchar(30) DEFAULT 'scrollspeed',
  `Paramvalue4` varchar(5) DEFAULT '2',
  `Description4` varchar(50) DEFAULT NULL,
  `Username` varchar(20) NOT NULL DEFAULT ''
) ENGINE=MyISAM DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;

-- --------------------------------------------------------

--
-- Structure de la table `usertool_sharenote`
--

CREATE TABLE `usertool_sharenote` (
  `IDShare` int(11) NOT NULL,
  `Username` varchar(20) NOT NULL DEFAULT '',
  `IDNote` int(11) NOT NULL DEFAULT 0,
  `Dateshare` date NOT NULL DEFAULT '0000-00-00',
  `Lastaccess` date NOT NULL DEFAULT '0000-00-00'
) ENGINE=MyISAM DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;

-- --------------------------------------------------------

--
-- Structure de la table `utilisateur`
--

CREATE TABLE `utilisateur` (
  `IDU` bigint(20) NOT NULL,
  `Usager` varchar(70) NOT NULL DEFAULT '',
  `Trace` tinyint(4) NOT NULL DEFAULT 0,
  `IDTypeU` tinyint(4) NOT NULL DEFAULT 0
) ENGINE=MyISAM DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci COMMENT='Informations d''utilisateur a tracer';

--
-- Index pour les tables déchargées
--

--
-- Index pour la table `activite`
--
ALTER TABLE `activite`
  ADD PRIMARY KEY (`IDAct`);

--
-- Index pour la table `categorie`
--
ALTER TABLE `categorie`
  ADD PRIMARY KEY (`IDCat`);

--
-- Index pour la table `transition`
--
ALTER TABLE `transition`
  ADD PRIMARY KEY (`IDTran`,`Utilisateur`);

--
-- Index pour la table `typeu`
--
ALTER TABLE `typeu`
  ADD PRIMARY KEY (`IDTypeU`);

--
-- Index pour la table `userfiles`
--
ALTER TABLE `userfiles`
  ADD PRIMARY KEY (`ID`);

--
-- Index pour la table `usertool`
--
ALTER TABLE `usertool`
  ADD PRIMARY KEY (`IDUser`);

--
-- Index pour la table `usertool_notes`
--
ALTER TABLE `usertool_notes`
  ADD PRIMARY KEY (`IDNote`);

--
-- Index pour la table `usertool_param`
--
ALTER TABLE `usertool_param`
  ADD PRIMARY KEY (`IDParam`);

--
-- Index pour la table `usertool_sharenote`
--
ALTER TABLE `usertool_sharenote`
  ADD PRIMARY KEY (`IDShare`);

--
-- Index pour la table `utilisateur`
--
ALTER TABLE `utilisateur`
  ADD PRIMARY KEY (`IDU`);

--
-- AUTO_INCREMENT pour les tables déchargées
--

--
-- AUTO_INCREMENT pour la table `activite`
--
ALTER TABLE `activite`
  MODIFY `IDAct` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT pour la table `categorie`
--
ALTER TABLE `categorie`
  MODIFY `IDCat` mediumint(9) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT pour la table `transition`
--
ALTER TABLE `transition`
  MODIFY `IDTran` bigint(20) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT pour la table `typeu`
--
ALTER TABLE `typeu`
  MODIFY `IDTypeU` smallint(6) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT pour la table `userfiles`
--
ALTER TABLE `userfiles`
  MODIFY `ID` bigint(20) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT pour la table `usertool`
--
ALTER TABLE `usertool`
  MODIFY `IDUser` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT pour la table `usertool_notes`
--
ALTER TABLE `usertool_notes`
  MODIFY `IDNote` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT pour la table `usertool_param`
--
ALTER TABLE `usertool_param`
  MODIFY `IDParam` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT pour la table `usertool_sharenote`
--
ALTER TABLE `usertool_sharenote`
  MODIFY `IDShare` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT pour la table `utilisateur`
--
ALTER TABLE `utilisateur`
  MODIFY `IDU` bigint(20) NOT NULL AUTO_INCREMENT;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
